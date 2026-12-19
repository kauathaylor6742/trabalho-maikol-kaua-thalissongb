"""Fontes de credenciais com arquivos descartáveis e certificado simulado."""
import base64
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from config import firebase_config, settings
from utils.erros import ConfiguracaoInvalida


class FontesFirebase(TestCase):
    def setUp(self):
        pasta = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(settings, "BASE_DIR", pasta))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.certificado = self.enterContext(patch("firebase_admin.credentials.Certificate"))
        self.local = pasta / "firebase_credentials.json"
        self.dados = {"project_id": "demo-local", "descricao": "Demonstração"}
        self.json = json.dumps(self.dados, ensure_ascii=False, separators=(",", ":"))

    def conferir(self, conteudo):
        self.local.write_bytes(conteudo.encode("utf-8"))
        resultado = firebase_config._carregar_credenciais()
        self.assertIs(resultado, self.certificado.return_value)
        self.certificado.assert_called_once_with(self.dados)

    def rejeitar(self, conteudo):
        self.local.write_text(conteudo, encoding="utf-8")
        with self.assertRaisesRegex(ConfiguracaoInvalida, "JSON"):
            firebase_config._carregar_credenciais()
        self.certificado.assert_not_called()

    def test_compacto(self):
        self.conferir(self.json)

    def test_espacos_iniciais(self):
        self.conferir("   " + self.json)

    def test_linhas_iniciais(self):
        self.conferir("\r\n\n" + self.json)

    def test_espacos_finais(self):
        self.conferir(self.json + "   ")

    def test_linhas_finais(self):
        self.conferir(self.json + "\n\n")

    def test_multilinha(self):
        self.conferir(json.dumps(self.dados, indent=2))

    def test_bom(self):
        self.conferir("\ufeff \n" + self.json)

    def test_invalido(self):
        self.rejeitar("  {incompleto")

    def test_vazio(self):
        self.rejeitar("")

    def test_em_branco(self):
        self.rejeitar("   ")

    def test_escapes_internos(self):
        self.dados["private_key"] = "  exemplo\nsegunda linha\\n  "
        self.conferir("\n " + json.dumps(self.dados) + "\n")

    def test_ambiente(self):
        os.environ["FIREBASE_CREDENTIALS_JSON"] = "\n " + self.json
        firebase_config._carregar_credenciais()
        self.certificado.assert_called_once_with(self.dados)

    def test_prioridade_ambiente(self):
        os.environ["FIREBASE_CREDENTIALS_JSON"] = self.json
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = "ausente.json"
        self.conferir("{}")

    def test_prioridade_arquivo_indicado(self):
        indicado = self.local.with_name("alternativo.json")
        indicado.write_text("  " + self.json, encoding="utf-8")
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = indicado.name
        self.conferir("{}")

    def test_base64_local(self):
        self.conferir(" \n" + base64.b64encode(self.json.encode()).decode() + "\n")

    def test_base64_ambiente(self):
        os.environ["FIREBASE_CREDENTIALS_JSON"] = base64.b64encode(self.json.encode()).decode()
        firebase_config._carregar_credenciais()
        self.certificado.assert_called_once_with(self.dados)

    def test_valor_copiado_do_painel(self):
        for valor in ("'" + self.json + "'", '"' + self.json + '"', json.dumps(self.json),
                      "FIREBASE_CREDENTIALS_JSON='" + self.json + "'", "\ufeff" + self.json):
            self.assertEqual(firebase_config._decodificar(valor), self.dados)

    def test_quebras_na_chave(self):
        pem = "-----BEGIN PRIVATE KEY-----\nexemplo\n-----END PRIVATE KEY-----\n"
        bruto = json.dumps(dict(self.dados, private_key=pem))
        for valor in (bruto, bruto.replace("\\n", "\n"), bruto.replace("\\n", "\\\\n")):
            self.assertEqual(firebase_config._decodificar(valor)["private_key"], pem)

    def test_vercel_nao_usa_arquivo_local(self):
        self.local.write_text(self.json)
        with patch.object(settings, "EM_VERCEL", True):
            with self.assertRaisesRegex(ConfiguracaoInvalida, "FIREBASE_CREDENTIALS_JSON"):
                firebase_config._carregar_credenciais()

    def test_oauth_recusado_antes_do_grpc(self):
        from google.auth.exceptions import RefreshError
        self.local.write_text(self.json)
        credencial = self.certificado.return_value.get_credential.return_value
        credencial.valid = False
        credencial.refresh.side_effect = RefreshError("invalid_grant")
        with self.assertRaises(RefreshError):
            firebase_config._carregar_credenciais()
        credencial.refresh.assert_called_once()
