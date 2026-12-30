import pytest

from automation.core.assertions import assert_status

pytestmark = [pytest.mark.regression, pytest.mark.authentication]


@pytest.mark.smoke
def test_valid_login_issues_a_working_session(booker, session_token):
    assert_status(booker.auth.validate(session_token), 200)


@pytest.mark.negative
def test_invalid_login_does_not_issue_a_session(booker):
    response = booker.auth.login({
        "username": "apiforge-invalid-user",
        "password": "intentionally-invalid",
    })

    assert_status(response, 403)
    issued_token = "token" in response.cookies
    assert not issued_token, "Rejected login must not issue a session cookie"


@pytest.mark.negative
def test_login_requires_a_password(booker):
    assert_status(booker.auth.login({"username": "apiforge-invalid-user"}), 403)


def test_logout_revokes_the_session(booker, session_token):
    assert_status(booker.auth.logout(session_token), 200)
    assert_status(booker.auth.validate(session_token), 403)
