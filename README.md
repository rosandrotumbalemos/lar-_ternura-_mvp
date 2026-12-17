# Projeto de Extensão Tecnológica — Gestão Digital de Doações e Voluntariado (Associação Lar Ternura)

> **Status do Projeto:** MVP Funcional Desenvolvido (pronto para implantação e coleta de métricas em campo)  
> **Disciplina:** Projeto de Extensão Tecnológica  
> **Instituição Atendida:** [Associação Lar Ternura](https://www.larternura.org.br/) (Organização sem fins lucrativos — CNPJ: 44.807.261/0001-93)  
> **Localização:** Rua Inácio Cervantes, nº 630, Parque Ipê, São Paulo – SP (CEP: 05572-000 | Acesso pelo km 19 da Rodovia Raposo Tavares)

---

## 1. Contexto e Problema Real

A **Associação Lar Ternura** é uma entidade filantrópica sem fins lucrativos fundada em **1980** por **D. Ema Carvalho**, dedicada ao atendimento, habilitação, reabilitação e inclusão social de **pessoas com deficiência** em regime de abrigo, oferecendo assistência social, fisioterapia e terapia ocupacional.

Por sobreviver exclusivamente de doações da comunidade e de empresas — além de eventos beneficentes e bazar próprio —, a instituição enfrenta o desafio contínuo de organizar e engajar doações de **itens essenciais** (alimentos, fraldas descartáveis, material de higiene pessoal e limpeza, remédios e roupas) e de gerenciar o **tempo e a participação de voluntários**.

### Diagnóstico Inicial (Baseline)
* `[PREENCHER: Descrever como o controle era feito antes da intervenção na instituição — ex.: planilhas dispersas, anotações em papel, controle informal]`
* `[PREENCHER: Tempo médio ou dificuldade medida antes da solução — ex.: tempo para registrar uma doação ou localizar um voluntário]`

---

## 2. Alinhamento aos ODS (Objetivos de Desenvolvimento Sustentável)

* **ODS 3 (Saúde e Bem-Estar):** Apoio à continuidade dos cuidados de saúde e assistência às pessoas com deficiência atendidas pela instituição.
* **ODS 10 (Redução das Desigualdades):** Fortalecimento de uma organização voltada à proteção e inclusão social de um grupo em situação de vulnerabilidade.
* **ODS 12 (Consumo e Produção Responsáveis):** Organização do fluxo de doações e controle de validade de insumos para reduzir perdas e desperdícios.

> **Nota de rigor:** O projeto busca *contribuir* para esses objetivos por meio de uma intervenção tecnológica focada e mensurável na rotina da instituição.

---

## 3. A Solução (MVP Social) e Pilares Tecnológicos

O sistema foi desenvolvido em Python nos três caminhos propostos pela disciplina:

1. **Automatizar (Processos Sociais):**
   * Fluxo completo de doações (**entrada → estoque → validade → saída/distribuição**) com bloqueio automático de saldo negativo.
   * Cadastro e controle de status (ativo/inativo) de voluntários por área de atuação e disponibilidade.
2. **Entender (Dados e Tomada de Decisão):**
   * Painel de indicadores em tempo real com contagem de itens, alertas de **estoque mínimo**, alertas de **validade crítica (≤ 30 dias ou vencidos)** e gráfico de distribuição por categoria.
3. **Proteger (Segurança e Privacidade):**
   * Autenticação com senha protegida via `PBKDF2-HMAC-SHA256` + *salt* aleatório e perfis de acesso (`admin` e `operador`).
   * Mascaramento automático de contatos de voluntários na visualização geral e anonimização opcional na exportação CSV (boas práticas de LGPD).
   * Registo de auditoria (`logs_auditoria`) e download direto de backups em `.csv` (UTF-8 com BOM) e `.db` (SQLite).

---

## 4. Tecnologias Utilizadas e Estrutura do Repositório

* **Linguagem:** Python 3.10+
* **Interface Web:** Streamlit (`streamlit>=1.35.0`)
* **Manipulação de Dados:** Pandas (`pandas>=2.0.0`)
* **Banco de Dados:** SQLite 3 (embutido no Python, sem necessidade de servidor externo)
* **Testes Automatizados:** `unittest` (biblioteca padrão do Python)

```text
lar_ternura_mvp/
├── app.py                  # Aplicação web Streamlit (Login, Painel, Estoque, Voluntários, Segurança)
├── requirements.txt        # Dependências do projeto
├── .gitignore              # Exclusão de cache, ambiente virtual e banco local
├── README.md               # Documentação do repositório
├── src/
│   ├── __init__.py
│   ├── database.py         # Conexão e criação das tabelas SQLite
│   ├── auth.py             # Autenticação PBKDF2, auditoria e mascaramento LGPD
│   └── services.py         # Regras de negócio (entrada/saída, alertas, voluntários, backup)
└── tests/
    ├── __init__.py
    └── test_mvp.py         # Suíte de testes unitários automatizados
```

---

## 5. Como Executar o Projeto Localmente

```bash
# 1. Clonar o repositório
git clone <URL_DO_REPOSITORIO>
cd lar_ternura_mvp

# 2. Criar e ativar ambiente virtual (recomendado)
python3 -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Executar a aplicação web
streamlit run app.py
```

### Credenciais Iniciais de Acesso
Na primeira execução, o banco SQLite é criado automaticamente em `data/lar_ternura.db` com o usuário administrador padrão:
* **Usuário:** `admin`
* **Senha:** `larternura2026`

> **Importante:** Altere a senha padrão imediatamente após o primeiro login na aba **🔒 Segurança e Backup**.

### Executar os Testes Automatizados

```bash
python3 -m unittest discover -s tests -v
```

---

## 6. Métricas de Impacto (Antes vs. Depois)

| Tipo de Métrica | Indicador | Antes (Baseline) | Depois (Pós-Implantação) | Evidência |
| :--- | :--- | :--- | :--- | :--- |
| **Operacional** | Tempo médio para registar/consultar uma doação | `[PREENCHER]` | `[PREENCHER]` | `[PREENCHER]` |
| **Operacional** | Registos incompletos ou duplicados | `[PREENCHER]` | `[PREENCHER]` | `[PREENCHER]` |
| **Técnica** | Cobertura de testes automatizados e rotina de backup | `[PREENCHER]` | 5 testes unitários aprovados; backup CSV/SQLite ativo | `tests/test_mvp.py` |
| **Impacto / Qualitativa** | Percepção da equipe e validação pela instituição | `[PREENCHER]` | `[PREENCHER]` | `[PREENCHER]` |

---

## 7. Evidências de Aplicação e Equipe

* **Registos de planeamento, reuniões e implantação:** `[PREENCHER: Inserir pasta /docs/evidencias ou prints das telas e testes]`
* **Carta / Validação da instituição:** `[PREENCHER: Referenciar documento enviado à professora, se aplicável]`

### Integrantes do Grupo
* `[Nome completo 1 — RA / Curso]`
* `[Nome completo 2 — RA / Curso]`
* `[Nome completo 3 — RA / Curso]`
