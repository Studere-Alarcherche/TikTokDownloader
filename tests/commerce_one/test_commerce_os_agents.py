from commerce_one.commerce_os.agents import AgentCandidate, detect_agents


def test_detect_agents_finds_known_executables_from_path(tmp_path):
    codex = tmp_path / "codex"
    codex.write_text("#!/bin/sh\nprintf 'codex-cli 0.142.0\\n'\n", encoding="utf-8")
    codex.chmod(0o755)

    agents = detect_agents(path_env=str(tmp_path))

    assert agents == [
        AgentCandidate(
            agent_id="codex",
            display_name="Codex CLI",
            executable_path=str(codex),
            detected_status="installed",
        )
    ]


def test_detect_agents_does_not_include_hermes_by_default(tmp_path):
    hermes = tmp_path / "hermes"
    hermes.write_text("#!/bin/sh\nprintf 'Hermes Agent\\n'\n", encoding="utf-8")
    hermes.chmod(0o755)

    assert detect_agents(path_env=str(tmp_path)) == []
