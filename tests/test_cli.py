import json
from xml.etree import ElementTree

from click.testing import CliRunner

from mdtest.cli import main


def test_version_and_list(tmp_path):
    runner = CliRunner()
    assert runner.invoke(main, ["--version"]).exit_code == 0
    doc = tmp_path / "a.md"
    doc.write_text("```bash test\necho hi\n```\n", encoding="utf-8")
    result = runner.invoke(main, ["list", str(tmp_path)])
    assert result.exit_code == 0 and "bash" in result.output


def test_no_blocks_and_bad_path(tmp_path):
    runner = CliRunner()
    empty = tmp_path / "empty.md"
    empty.write_text("nothing", encoding="utf-8")
    assert "no test blocks found" in runner.invoke(main, ["run", str(empty)]).output
    assert runner.invoke(main, ["list", str(tmp_path / "missing")]).exit_code == 2


def test_docker_unavailable_clean_exit(tmp_path):
    from unittest.mock import patch

    doc = tmp_path / "a.md"
    doc.write_text("```bash test\necho hi\n```\n", encoding="utf-8")
    with patch("mdtest.cli.DockerBackend.ping", side_effect=RuntimeError("daemon offline")):
        result = CliRunner().invoke(main, ["run", str(doc)])
    assert result.exit_code == 3 and "Start Docker" in result.output


def test_init_refuses_overwrite_and_force(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    assert runner.invoke(main, ["init"]).exit_code == 0
    assert runner.invoke(main, ["init"]).exit_code == 2
    assert runner.invoke(main, ["init", "--force"]).exit_code == 0
    assert "[run]" in (tmp_path / "mdtest.toml").read_text(encoding="utf-8")


def test_invalid_config_is_usage_error(tmp_path):
    config = tmp_path / "bad.toml"
    config.write_text("[run]\ntimeout = -1", encoding="utf-8")
    md = tmp_path / "a.md"
    md.write_text("```bash test\necho ok\n```", encoding="utf-8")
    result = CliRunner().invoke(main, ["run", "--config", str(config), str(md)])
    assert result.exit_code == 2 and "timeout" in result.output


def test_json_junit_cli_formats(tmp_path, monkeypatch):
    from mdtest.models import Result

    doc = tmp_path / "example.md"
    doc.write_text("```bash test\necho ok\n```", encoding="utf-8")
    monkeypatch.setattr("mdtest.cli.DockerBackend.ping", lambda self: None)
    monkeypatch.setattr("mdtest.cli.DockerBackend.close", lambda self: None)
    monkeypatch.setattr(
        "mdtest.cli.run_block", lambda block, backend, settings, index: Result(block, "PASS")
    )
    runner = CliRunner()
    output = runner.invoke(main, ["run", str(doc), "--format", "json"])
    assert output.exit_code == 0 and json.loads(output.output)["summary"]["pass"] == 1
    output = runner.invoke(main, ["run", str(doc), "--format", "junit"])
    assert output.exit_code == 0 and ElementTree.fromstring(output.output).tag == "testsuites"
