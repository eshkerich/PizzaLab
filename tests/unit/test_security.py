from app.services.security import SecurityService


def test_password_hash_is_not_plaintext_and_can_be_verified():
    encoded = SecurityService.hash_password("Correct-Horse-Battery")
    assert encoded != "Correct-Horse-Battery"
    assert SecurityService.verify_password("Correct-Horse-Battery", encoded)


def test_password_verification_rejects_wrong_password():
    encoded = SecurityService.hash_password("Correct-Horse-Battery")
    assert not SecurityService.verify_password("incorrect", encoded)


def test_password_verification_rejects_corrupted_hash():
    assert not SecurityService.verify_password("anything", "broken-hash")


def test_access_tokens_are_random_and_hash_deterministically():
    first = SecurityService.issue_token()
    second = SecurityService.issue_token()
    assert first != second
    assert SecurityService.hash_token(first) == SecurityService.hash_token(first)
    assert SecurityService.hash_token(first) != first
