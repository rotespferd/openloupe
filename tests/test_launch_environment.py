from openloupe.launch_environment import launch_environment

ENVIRONMENT = {
    "PATH": "/nix/store/abc-python3/bin:/nix/store/def-tool/bin:/home/ich/bin:/usr/bin",
    "PYTHONNOUSERSITE": "true",
    "QT_PLUGIN_PATH": "/plugins",
}


def test_nix_python_of_openloupe_is_hidden_from_started_programs():
    original = dict(ENVIRONMENT)
    assert launch_environment(ENVIRONMENT, "/nix/store/abc-python3") == {
        "PATH": "/nix/store/def-tool/bin:/home/ich/bin:/usr/bin",
        "QT_PLUGIN_PATH": "/plugins",
    }
    assert original == ENVIRONMENT


def test_other_installations_keep_the_environment_of_the_user():
    assert launch_environment(ENVIRONMENT, "/usr") == ENVIRONMENT


def test_missing_path_stays_missing():
    assert launch_environment({}, "/nix/store/abc-python3") == {}
