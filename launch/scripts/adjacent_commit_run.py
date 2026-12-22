'''
usage:
export GITHUB_TOKEN=... # for linux
$env:GITHUB_TOKEN=...   # for windows
python -m launch.scripts.adjacent_commit_run --config-path ...
'''

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from copy import deepcopy
from datetime import datetime
from functools import partial
import os, json
from pathlib import Path
import shutil
import tempfile
import threading
from typing import Literal, Optional, TypedDict, DefaultDict
from urllib.parse import quote
from fire import Fire
import requests

from launch.scripts.parser import run_parser
from launch.run import run_setup, run_organize
from launch.core.runtime import SetupRuntime
from launch.utilities.config import Config, load_config
from launch.scripts import collect

MAX_ITERATION = 8
commit_cache_dir = Path(__file__).resolve().parents[2] / ".cache" / "adjacent_commit_run"
TEST_COUNT_THRESHOLD_FOR_COMMITS_BEFORE = 0.80

_commit_cache_lock = threading.Lock()

class SWEInstance(TypedDict):
    instance_id: str
    repo: str
    base_commit: str
    created_at: str
    test_status: dict[str, Literal['pass', 'fail', 'skip']]
    log_parser: str
    rebuild_cmds: list[str]
    test_cmds: list[str]
    print_cmds: list[str]
    docker_image: str
    docker_image_layers: dict[str, list[str]]
    per_test_command_generator: Optional[str]
    pertest_command: Optional[str]

class Group(TypedDict):
    before: list[SWEInstance]
    medium: list[SWEInstance]
    after: list[SWEInstance]

def logger(config: Config, repo: str, base_commit: str, epoch: int|str, text: str):
    os.makedirs(os.path.join(config.workspace_root, "adjacent_commit_run_log", repo, base_commit), exist_ok=True)
    log_path = os.path.join(config.workspace_root, "adjacent_commit_run_log", repo, base_commit, f"docker_round{epoch}.log")
    current_time = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    with open(log_path, "a") as f:
        f.write(
            f"\n\n>>>>>>[{current_time}]\n{text}\n<<<<<<\n\n"
        )

def launch_one_round(config: Config, dataset: list[SWEInstance], instance_ids: list[str]) -> list[SWEInstance]:
    run_setup(config, dataset)
    success_repos = collect.main(config.workspace_root, platform = config.platform, step = "setup", instance_ids = instance_ids)
    run_organize(config, success_repos)
    success_repos = collect.main(config.workspace_root, platform = config.platform, step = "organize", instance_ids = instance_ids)
    return success_repos

def split_commits_for_one_repo(instances: list[SWEInstance]) -> Group:
    """Use the earliest base commit as medium so newer builds never seed older ones."""
    if not instances:
        raise ValueError("instances must not be empty")

    repo = instances[0]["repo"]
    if any(instance["repo"] != repo for instance in instances):
        raise ValueError("all instances must belong to the same repository")

    missing_timestamps = [
        instance["instance_id"]
        for instance in instances
        if not instance.get("created_at")
    ]
    if missing_timestamps:
        raise ValueError(
            "instances are missing created_at: " + ", ".join(missing_timestamps)
        )

    # created_at is the PR creation time, not the base commit time.
    for instance in instances:
        try:
            datetime.fromisoformat(instance["created_at"])
        except (AttributeError, TypeError, ValueError) as error:
            raise ValueError(
                f"invalid created_at for {instance['instance_id']}: "
                f"{instance['created_at']!r}"
            ) from error

    commits = dict.fromkeys(instance["base_commit"] for instance in instances)
    if len(commits) == 1:
        return {"before": [], "medium": list(instances), "after": []}

    with _commit_cache_lock:
        timestamps = _load_commit_cache(repo)
        initial_size = len(timestamps)
        try:
            for commit in commits:
                if commit not in timestamps:
                    timestamps[commit] = _fetch_commit_timestamp(repo, commit)
        finally:
            # Keep successful lookups even if a later request fails.
            if len(timestamps) != initial_size:
                _write_commit_cache(repo, timestamps)

    # min keeps the first SHA in input order when timestamps tie.
    earliest = min(commits, key=timestamps.__getitem__)
    return {
        "before": [],
        "medium": [i for i in instances if i["base_commit"] == earliest],
        "after": [i for i in instances if i["base_commit"] != earliest],
    }


def _commit_cache_path(repo: str) -> Path:
    # URL encoding keeps each repository in one file without filename
    # collisions or user-controlled subdirectories.
    global commit_cache_dir
    return commit_cache_dir / f"{quote(repo, safe='')}.json"


def _load_commit_cache(repo: str) -> dict[str, float]:
    cache_path = _commit_cache_path(repo)
    try:
        with cache_path.open(encoding="utf-8") as cache_file:
            payload = json.load(cache_file)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}

    if (
        not isinstance(payload, dict)
        or payload.get("repo") != repo
        or not isinstance(payload.get("timestamps"), dict)
    ):
        return {}

    return {
        commit: timestamp
        for commit, timestamp in payload["timestamps"].items()
        if isinstance(timestamp, (int, float)) and not isinstance(timestamp, bool)
    }


def _write_commit_cache(repo: str, timestamps: dict[str, float]) -> None:
    cache_path = _commit_cache_path(repo)
    cache_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=cache_path.parent,
            prefix=f".{cache_path.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = temporary_file.name
            json.dump(
                {"repo": repo, "timestamps": timestamps},
                temporary_file,
                indent=2,
                sort_keys=True,
            )
            temporary_file.write("\n")
        os.replace(temporary_path, cache_path)
    finally:
        if temporary_path is not None and os.path.exists(temporary_path):
            os.unlink(temporary_path)


def _fetch_commit_timestamp(repo: str, commit: str) -> float:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2026-03-10",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    url = f"https://api.github.com/repos/{quote(repo, safe='/')}/git/commits/{quote(commit, safe='')}"
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        return datetime.fromisoformat(response.json()["committer"]["date"]).timestamp()
    except (requests.RequestException, KeyError, TypeError, ValueError) as error:
        raise RuntimeError(f"could not get commit timestamp for {commit} in {repo}") from error


def apply_res_for_same_commit(
        current_instance: SWEInstance, 
        medium_instance: SWEInstance, 
    ) -> SWEInstance:
    current_instance["rebuild_cmds"] = medium_instance["rebuild_cmds"]
    current_instance["test_cmds"] = medium_instance["test_cmds"]
    current_instance["print_cmds"] = medium_instance["print_cmds"]
    current_instance["log_parser"] = medium_instance["log_parser"]
    current_instance["test_status"] = medium_instance["test_status"]
    if medium_instance.get("per_test_command_generator", False):
        current_instance["per_test_command_generator"] = medium_instance["per_test_command_generator"]
    if medium_instance.get("pertest_command", False):
        current_instance["pertest_command"] = medium_instance["pertest_command"]
    current_instance["docker_image"] = medium_instance["docker_image"]
    current_instance["docker_image_layers"] = medium_instance["docker_image_layers"]
    return current_instance

def run_one_commit_test(
        base_commit: str, 
        medium_instance: SWEInstance, 
        after_medium: bool,
        config: Config,
    ) -> tuple[SWEInstance, bool] :
    success: bool = False
    commands = [
        "git config --global user.email example@gmail.com",
        "git config --global user.name haha",
        f"git fetch origin {base_commit}",
        "git checkout -b wipcheckoutbackup",
        "git add -A",
        "git commit --no-verify -m 'temp'",
        "git checkout main ; git checkout master", 
        f"git reset --hard {base_commit}",
        "git cherry-pick --no-commit -Xours wipcheckoutbackup",
        "git reset",
        "git branch -D wipcheckoutbackup"
    ]
    res: SWEInstance = {}
    res["repo"] = medium_instance["repo"]
    res["base_commit"] = base_commit
    medium_commit_short = medium_instance["base_commit"][:6]
    instance_logger = partial(logger, config=config, repo=medium_instance["repo"], base_commit=base_commit, epoch=medium_commit_short)
    status: dict[str, Literal['pass', 'fail', 'skip']] | None = None
    os.makedirs(os.path.join(config.workspace_root, "adjacent_commit_run_log", medium_instance["repo"], base_commit), exist_ok=True)

    test_log_dir = os.path.join(config.workspace_root, "adjacent_commit_run_log", medium_instance["repo"], base_commit, f"test_status_round{medium_commit_short}.json")
    if os.path.exists(test_log_dir):
        with open(test_log_dir) as f:
            content = f.read()
        try:
            status = json.loads(content)
        except:
            status = None
    if status is not None:
        instance_logger(text="Loaded existing test status from cached results.")
    else:
        container = SetupRuntime.from_launch_image(medium_instance["docker_image"], base_commit, config.platform, config.timeout)
        for command in commands:
            out = container.send_command(command).to_observation()
            instance_logger(text=out)
        out = container.send_command(" ; ".join(medium_instance["rebuild_cmds"])).to_observation()
        instance_logger(text=out)
        out = container.send_command(" ; ".join(medium_instance["test_cmds"])).to_observation()
        instance_logger(text=out)
        log = container.send_command(" ; ".join(medium_instance["print_cmds"])).output
        instance_logger(text=log[:20000])
        status = run_parser(medium_instance["log_parser"], log)
        with open(test_log_dir, "w") as f:
            json.dump(status, f, indent=True)
        container.cleanup()
        del container

    current_passed = len([k for k, v in status.items() if 'pass' in v.lower()])
    medium_passed = len([k for k, v in medium_instance["test_status"].items() if 'pass' in v.lower()])
    instance_logger(text=f"Current commit passed: {current_passed} tests. Ref medium commit passed: {medium_passed} tests.")
    if after_medium and current_passed >= medium_passed:
        success = True
    if (not after_medium) and current_passed >= int(medium_passed*TEST_COUNT_THRESHOLD_FOR_COMMITS_BEFORE):
        success = True
    instance_logger(text="Checkout success!" if success else "Checkout failed...")
    print(medium_instance["repo"], "at", base_commit, ":", "Checkout success!" if success else "Checkout failed...", flush=True)
    if not success:
        return res, False

    result_dir = os.path.join(config.workspace_root, "adjacent_commit_run_log", medium_instance["repo"], base_commit, f"result_round{medium_commit_short}.json")
    if os.path.exists(result_dir):
        with open(result_dir) as f:
            content = f.read()
        try:
            res = json.loads(content)
        except:
            pass
    if len(res) < 5:
        container = SetupRuntime.from_launch_image(medium_instance["docker_image"], base_commit, config.platform, config.timeout)
        for command in commands:
            out = container.send_command(command).to_observation()
            instance_logger(text=out)
        tag = medium_instance["repo"].replace("/", "").replace("-", "").replace("_", "").lower() + base_commit
        container.commit(image_name=config.image_prefix, tag=tag)
        instance_logger(text=f"Image {config.image_prefix}:{tag} committed successfully!")
        container.cleanup()
        del container

        res["rebuild_cmds"] = medium_instance["rebuild_cmds"]
        res["test_cmds"] = medium_instance["test_cmds"]
        res["print_cmds"] = medium_instance["print_cmds"]
        res["log_parser"] = medium_instance["log_parser"]
        res["test_status"] = status
        if medium_instance.get("per_test_command_generator", False):
            res["per_test_command_generator"] = medium_instance["per_test_command_generator"]
        if medium_instance.get("pertest_command", False):
            res["pertest_command"] = medium_instance["pertest_command"]
        res["docker_image"] = f"{config.image_prefix}:{tag}"
        res["docker_image_layers"] = deepcopy(medium_instance["docker_image_layers"])
        res["docker_image_layers"]["switch_commit_layer"] = commands
        with open(result_dir, "w") as f:
            json.dump(res, f, indent=True)
    return res, True

def printer(iteration: int, groups: dict[str, Group], give_up_count: int):
    group_count = [len(group["medium"])+len(group["after"]) for group in groups.values()]
    print(
        f"Iteration No.{iteration+1}/{MAX_ITERATION}. \n"
        f"{len(groups)} groups to be processed, "
        f"Max group size: {max(group_count)}, "
        f"Min group size: {min(group_count)}. \n"
        f"Num of failed instances: {give_up_count}. ",
        flush=True
    )

def update_res(
        root: str, 
        prev_success_instances: list[SWEInstance], 
        new_success_instances: list[SWEInstance] = []
    ) -> None:
    if new_success_instances:
        prev_success_instances.extend(new_success_instances)
    res_path = os.path.join(root, "result.jsonl")
    with open(res_path, "w") as f:
        for i in prev_success_instances:
            f.write(json.dumps(i)+"\n")
    print(f"Saved {len(prev_success_instances)} successful instances to {res_path}.", flush=True)
    return

def main(config_path: str):

    # define core vars that update through iterations
    all_success_instances: list[SWEInstance] = []
    failed_once: set[str] = set()
    give_up: set[str] = set()
    groups: dict[str, Group] # instance_id: instance_list
    todos: list[SWEInstance]
    todo_ids: list[str]
    
    config: Config = load_config(config_path)
    assert config.mode.get("organize", False), '''The adjacent commit run script must get test status to work, so the organize stage is required. In your config file, set 
```
"mode": {
    "setup": true,
    "organize": true
}
```
'''
    with open(config.dataset) as f:
        dataset = [json.loads(line) for line in f]
    global commit_cache_dir
    commit_cache_dir = Path(config.workspace_root) / ".cache" / "adjacent_commit_run"

    groups_by_repo: DefaultDict[str, list[SWEInstance]] = defaultdict(list)
    for instance in dataset:
        groups_by_repo[instance["repo"]].append(instance)
    group_list = [split_commits_for_one_repo(repo_group) for repo_group in groups_by_repo.values()] # temp var
    groups = {group["medium"][0]["instance_id"]: group for group in group_list}
    todos = [group["medium"][0] for group in groups.values()]
    todo_ids = [i["instance_id"] for i in todos]

    for iteration in range(MAX_ITERATION):
        printer(iteration, groups, len(give_up))

        success_repos = launch_one_round(config, todos, todo_ids)
        all_success_instances_at_same_commit: list[SWEInstance] = [] # temp var
        for success_repo in success_repos:
            all_success_instances_at_same_commit.append(success_repo)
            if len(groups[success_repo["instance_id"]]["medium"]) > 1:
                for instance in groups[success_repo["instance_id"]]["medium"][1:]:
                    all_success_instances_at_same_commit.append(
                        apply_res_for_same_commit(instance, success_repo)
                    )
        update_res(config.workspace_root, all_success_instances, all_success_instances_at_same_commit)
        success_ids = [i["instance_id"] for i in success_repos] # temp var
        new_groups: dict[str, Group] = {} # temp var
        for failed_repo in [i for i in todos if i["instance_id"] not in success_ids]:
            failed_instance_id = failed_repo["instance_id"]
            if (failed_instance_id not in failed_once):
                failed_once.add(failed_instance_id)
                new_groups[failed_instance_id] = groups[failed_instance_id]
                shutil.rmtree(os.path.join(config.workspace_root, "playground", failed_instance_id))
                print(f"Instance {failed_instance_id} failed once. Will retry next iteration.")
            else:
                give_up.update([i["instance_id"] for i in groups[failed_instance_id]["medium"]])
                print(f"Instance {failed_instance_id} failed twice. Have to give up this instance and try other base commits (if any) for this repo.")
                group = groups[failed_instance_id]
                if not group["after"]:
                    continue
                new_group = split_commits_for_one_repo(group["after"])
                new_groups[new_group["medium"][0]["instance_id"]] = new_group

        exec_tasks: dict[tuple[str, str], tuple[str, SWEInstance, bool]] = {} # temp var
        instance_group_mapping: dict[tuple[str, str], str] = {} # temp var
        base_commit_instance_mapping: DefaultDict[tuple[str, str], list[SWEInstance]] = defaultdict(list)  # temp var
        for success_repo in success_repos:
            for is_after, instance in [(True, i) for i in groups[success_repo["instance_id"]]["after"]]:
                exec_tasks[(instance["repo"], instance["base_commit"])] =(instance["base_commit"], success_repo, is_after)
                instance_group_mapping[(instance["repo"], instance["base_commit"])] = success_repo["instance_id"]+str(is_after)
                base_commit_instance_mapping[(instance["repo"], instance["base_commit"])].append(instance)
        not_applicable_instances: DefaultDict[str, list[SWEInstance]] = defaultdict(list) # temp
        with ThreadPoolExecutor(max_workers=config.max_workers) as executor:
            futures = [
                executor.submit(run_one_commit_test, task[0], task[1], task[2], config)
                for task in exec_tasks.values()
            ]
            for future in as_completed(futures):
                result, success = future.result()
                repo_commit_index = (result["repo"], result["base_commit"])
                if success:
                    all_success_instances_at_same_commit: list[SWEInstance] = [] # temp var
                    for instance in base_commit_instance_mapping[repo_commit_index]:
                        all_success_instances_at_same_commit.append(apply_res_for_same_commit(instance, result))
                    update_res(config.workspace_root, all_success_instances, all_success_instances_at_same_commit)
                else:
                    # instances from the same repo before the success medium instance should be put into a new group
                    # instances from the same repo after the success medium instance should be put into a new group
                    not_applicable_instances[
                        instance_group_mapping[repo_commit_index]
                    ].extend(base_commit_instance_mapping[repo_commit_index])
        groups_list = [split_commits_for_one_repo(sub_group) for sub_group in not_applicable_instances.values()] # temp var
        for new_group in groups_list:
            new_groups[new_group["medium"][0]["instance_id"]] = new_group

        groups = new_groups
        todos = [group["medium"][0] for group in groups.values()]
        todo_ids = [i["instance_id"] for i in todos]
        if not todo_ids:
            break

    update_res(config.workspace_root, all_success_instances)

    return

if __name__ == "__main__":
    Fire(main)