def test_provisioning_writes_hash_only(monkeypatch, tmp_path, capsys):
    import getpass

    from modem.provision import provision

    def fake_getpass(prompt=""):
        assert prompt
        return "s3cret-password"

    monkeypatch.setattr(getpass, "getpass", fake_getpass)

    env_file = tmp_path / ".env"
    provision(str(env_file))

    content = env_file.read_text(encoding="utf-8")
    assert "s3cret-password" not in content
    assert content.startswith('INNER_HASH="') and len(content.strip()) > len('INNER_HASH=""')

    output = capsys.readouterr().out
    assert "s3cret-password" not in output
