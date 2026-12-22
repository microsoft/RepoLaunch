from unittest.mock import Mock

import pytest

from launch.scripts import adjacent_commit_run


def _instance(instance_id, commit="new", *, repo="o/r", created_at="2026-01-01T00:00:00Z"):
    return {
        "instance_id": instance_id,
        "repo": repo,
        "base_commit": commit,
        "created_at": created_at,
    }


def test_split_uses_earliest_commit_and_disk_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(adjacent_commit_run, "commit_cache_dir", tmp_path)
    dates = {"new": "2025-12-02T00:00:00Z", "old": "2025-12-01T00:00:00Z"}

    def get_commit(url, **kwargs):
        commit = url.removeprefix("https://api.github.com/repos/o/r/git/commits/")
        response = Mock()
        response.json.return_value = {"committer": {"date": dates.pop(commit)}}
        return response

    monkeypatch.setattr(adjacent_commit_run.requests, "get", get_commit)

    # The newer commit has more instances and the earliest PR.
    instances = [
        _instance("one"),
        _instance("two", "old", created_at="2026-02-01T00:00:00Z"),
        _instance("three"),
        _instance("four", "old", created_at="2026-03-01T00:00:00Z"),
        _instance("five"),
    ]
    expected = {
        "before": [],
        "medium": [instances[1], instances[3]],
        "after": [instances[0], instances[2], instances[4]],
    }

    assert adjacent_commit_run.split_commits_for_one_repo(instances) == expected
    assert not dates  # Each distinct commit was fetched exactly once.
    assert adjacent_commit_run.split_commits_for_one_repo(instances) == expected


def test_split_single_commit_needs_no_lookup(monkeypatch):
    monkeypatch.delattr(adjacent_commit_run.requests, "get")
    instances = [_instance("one"), _instance("two")]
    group = adjacent_commit_run.split_commits_for_one_repo(instances)
    assert group == {"before": [], "medium": instances, "after": []}


@pytest.mark.parametrize(
    ("instances", "message"),
    [
        ([], "must not be empty"),
        ([_instance("one"), _instance("two", repo="o/other")], "same repository"),
        ([_instance("one", created_at="invalid")], "invalid created_at"),
    ],
)
def test_split_validates_its_input(instances, message):
    with pytest.raises(ValueError, match=message):
        adjacent_commit_run.split_commits_for_one_repo(instances)
