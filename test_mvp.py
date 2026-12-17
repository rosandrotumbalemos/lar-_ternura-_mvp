"""Testes automatizados para o MVP da Associação Lar Ternura."""

from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest

from src.auth import (
    autenticar_usuario,
    criar_usuario,
    ensure_default_admin,
    hash_password,
    mascarar_contato_lgpd,
    verify_password,
)
from src.database import init_db
from src.services import (
    atualizar_status_voluntario,
    cadastrar_voluntario,
    exportar_csv_bytes,
    listar_estoque,
    listar_voluntarios,
    obter_alertas_estoque,
    obter_resumo_indicadores,
    registrar_entrada,
    registrar_saida,
)


class TestLarTernuraMVP(unittest.TestCase):
    """Valida regras de negócio, segurança LGPD e persistência SQLite."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_lar_ternura.db"
        init_db(self.db_path)
        ensure_default_admin(self.db_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_autenticacao_e_hash(self) -> None:
        hashed = hash_password("segredo123")
        self.assertTrue(verify_password("segredo123", hashed))
        self.assertFalse(verify_password("errada", hashed))

        user = autenticar_usuario("admin", "larternura2026", self.db_path)
        self.assertIsNotNone(user)
        self.assertEqual(user["perfil"], "admin")

        self.assertIsNone(autenticar_usuario("admin", "senha_incorreta", self.db_path))

        criar_usuario("maria", "Maria Silva", "operador", "senha456", "admin", self.db_path)
        operador = autenticar_usuario("maria", "senha456", self.db_path)
        self.assertIsNotNone(operador)
        self.assertEqual(operador["perfil"], "operador")

    def test_mascaramento_lgpd(self) -> None:
        self.assertEqual(mascarar_contato_lgpd("joao.silva@exemplo.com"), "jo***@exemplo.com")
        self.assertEqual(mascarar_contato_lgpd("(11) 98765-4321"), "***-4321")

    def test_fluxo_entrada_e_saida_estoque(self) -> None:
        item_id = registrar_entrada(
            nome="Fralda Geriátrica G",
            categoria="Fraldas Descartáveis",
            quantidade=20,
            unidade="pct",
            usuario="admin",
            estoque_minimo=5,
            db_path=self.db_path,
        )
        # Nova entrada no mesmo item deve somar ao saldo existente
        item_id_2 = registrar_entrada(
            nome="Fralda Geriátrica G",
            categoria="Fraldas Descartáveis",
            quantidade=10,
            unidade="pct",
            usuario="admin",
            estoque_minimo=5,
            db_path=self.db_path,
        )
        self.assertEqual(item_id, item_id_2)

        df = listar_estoque(self.db_path)
        self.assertEqual(len(df), 1)
        self.assertEqual(float(df.iloc[0]["quantidade"]), 30.0)

        novo_saldo = registrar_saida(item_id, 12, "Ala A", "admin", db_path=self.db_path)
        self.assertEqual(novo_saldo, 18.0)

        with self.assertRaises(ValueError):
            registrar_saida(item_id, 50, "Ala B", "admin", db_path=self.db_path)

    def test_alertas_estoque_baixo_e_validade(self) -> None:
        hoje = date(2026, 12, 17)
        proxima = (hoje + timedelta(days=10)).strftime("%Y-%m-%d")
        longa = (hoje + timedelta(days=120)).strftime("%Y-%m-%d")

        registrar_entrada(
            nome="Leite Integral",
            categoria="Alimentos",
            quantidade=3,
            unidade="L",
            usuario="admin",
            estoque_minimo=10,
            data_validade=proxima,
            db_path=self.db_path,
        )
        registrar_entrada(
            nome="Sabonete Líquido",
            categoria="Higiene Pessoal",
            quantidade=25,
            unidade="un",
            usuario="admin",
            estoque_minimo=5,
            data_validade=longa,
            db_path=self.db_path,
        )

        alertas = obter_alertas_estoque(dias_vencimento=30, referencia=hoje, db_path=self.db_path)
        self.assertEqual(len(alertas["estoque_baixo"]), 1)
        self.assertEqual(alertas["estoque_baixo"].iloc[0]["nome"], "Leite Integral")
        self.assertEqual(len(alertas["validade_critica"]), 1)
        self.assertEqual(alertas["validade_critica"].iloc[0]["nome"], "Leite Integral")

    def test_voluntarios_e_exportacao_csv(self) -> None:
        vol_id = cadastrar_voluntario(
            nome="Carlos Souza",
            contato="(11) 91234-5678",
            area_atuacao="Bazar Beneficente",
            disponibilidade="Sábados",
            usuario="admin",
            db_path=self.db_path,
        )
        df_mascarado = listar_voluntarios(mascarar_contato=True, db_path=self.db_path)
        self.assertEqual(df_mascarado.iloc[0]["contato"], "***-5678")

        atualizar_status_voluntario(vol_id, False, "admin", db_path=self.db_path)
        resumo = obter_resumo_indicadores(self.db_path)
        self.assertEqual(resumo["voluntarios_ativos"], 0)

        csv_bytes = exportar_csv_bytes("voluntarios", anonimizar=True, db_path=self.db_path)
        texto_csv = csv_bytes.decode("utf-8-sig")
        self.assertIn("Carlos Souza", texto_csv)
        self.assertIn("***-5678", texto_csv)
        self.assertNotIn("91234", texto_csv)


if __name__ == "__main__":
    unittest.main()
