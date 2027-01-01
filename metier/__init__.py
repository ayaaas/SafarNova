"""Règles métier partagées par l'API REST et le serveur MCP (partie B)."""


class ErreurMetier(Exception):
    """Erreur prévue par le contrat : un code stable et un message lisible par l'utilisateur."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def en_dict(self) -> dict:
        return {"ok": False, "erreur": {"code": self.code, "message": self.message}}
