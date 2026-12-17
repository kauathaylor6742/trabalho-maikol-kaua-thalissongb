"""Configuração em ambiente limpo sem abrir conexão com o Firebase."""
import os
import runpy
import unittest
from unittest.mock import patch


class Hospedagem(unittest.TestCase):
    def test_armazenamento(self):
        for plataforma, valor, esperado in [
            ('VERCEL', None, 'firestore'), ('VERCEL', '', 'firestore'),
            ('VERCEL', ' local ', 'firestore'), ('VERCEL', 'storage', 'storage'),
            ('RENDER', 'local', 'firestore'), (None, '', 'local')
        ]:
            ambiente = {'COOKIE_SECURE': '0'}
            if plataforma:
                ambiente[plataforma] = '1'
            if valor is not None:
                ambiente['STORAGE_BACKEND'] = valor
            with self.subTest(plataforma=plataforma, valor=valor), patch.dict(os.environ, ambiente, clear=True), patch('dotenv.load_dotenv') as carregar:
                config = runpy.run_path('config/settings.py')
                self.assertEqual(config['STORAGE_BACKEND'], esperado)
                if plataforma:
                    carregar.assert_not_called()
                    self.assertTrue(config['COOKIE_SECURE'])
                    with self.assertRaises(RuntimeError):
                        config['obter_secret_key']()
