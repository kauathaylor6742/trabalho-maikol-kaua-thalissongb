from unittest.mock import patch

from google.auth.exceptions import RefreshError

from config import settings
from tests.test_app import Base


class CadastroSemOAuth(Base):
    def test_formulario_avisa_e_gravacao_falha_sem_criar_conta(self):
        cliente = self.novo_cliente()
        erro = RefreshError("detalhe-confidencial")
        with patch.object(settings, "ADMIN_SETUP_TOKEN", "codigo"), patch(
                "services.auth_service.get_db", side_effect=erro):
            with self.assertLogs(self.app.logger, level="ERROR") as logs:
                r = cliente.get("/register")
                self.assertEqual(r.status_code, 200)
                self.assertIn('name="csrf_token"', r.text)
                self.assertIn('name="nome"', r.text)
                self.assertIn("indisponível", r.text)
                self.assertNotIn("detalhe-confidencial", r.text)
                r = self.cadastrar(cliente, "teste@example.org")
                self.assertEqual(r.status_code, 503)
                self.assertNotIn("detalhe-confidencial", r.text + str(logs.output))
        self.assertFalse(self.db.dump("usuarios"))
