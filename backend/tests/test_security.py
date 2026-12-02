import hashlib

from app.core.security import hash_password, verify_password


def test_deux_hachages_du_meme_mot_de_passe_sont_differents() -> None:
    assert hash_password("motdepasse-alice") != hash_password("motdepasse-alice")


def test_le_bon_mot_de_passe_est_accepte() -> None:
    condensat = hash_password("motdepasse-alice")
    assert verify_password("motdepasse-alice", condensat) is True


def test_un_mauvais_mot_de_passe_est_refuse() -> None:
    condensat = hash_password("motdepasse-alice")
    assert verify_password("motdepasse-bob", condensat) is False


def test_un_condensat_malforme_est_refuse_sans_erreur() -> None:
    # Cas de l'utilisateur de démonstration, dont le password_hash vaut "x".
    assert verify_password("motdepasse-alice", "x") is False


def test_un_condensat_avec_un_autre_cout_reste_verifiable() -> None:
    # Condensat fabriqué à la main avec 1 000 itérations : le coût doit être relu dans la chaîne.
    sel = bytes.fromhex("00" * 16)
    condensat = hashlib.pbkdf2_hmac("sha256", b"motdepasse-alice", sel, 1000)
    stocke = f"pbkdf2_sha256$1000${sel.hex()}${condensat.hex()}"
    assert verify_password("motdepasse-alice", stocke) is True
