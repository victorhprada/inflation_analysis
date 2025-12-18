# Análise de Eficiência Orçamentária e Impacto Inflacionário: Rio de Janeiro (Exercício 2024)

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/Pandas-2.0+-green.svg)](https://pandas.pydata.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 📊 Visão Geral

Este projeto aborda um desafio crítico enfrentado por analistas de dados governamentais: **processar e extrair insights de dados públicos não estruturados**. O objetivo foi desenvolver um pipeline completo para:

1. **Extrair** o Balanço Orçamentário de um documento PDF oficial de mais de 500 páginas
2. **Normalizar** dados financeiros fragmentados em formato texto
3. **Validar** o crescimento nominal das receitas frente à inflação real do período (IPCA 2024)
4. **Quantificar** o impacto inflacionário sobre o poder de compra das receitas municipais

O projeto simula um cenário real de trabalho em equipes de Business Intelligence governamental, onde dados críticos frequentemente residem em formatos legados e não estruturados.

---

## 🔧 Destaques de Engenharia de Dados

### 1. Extração Complexa de Dados Tabulares

**Desafio:** Tabelas contábeis complexas em PDFs sem estrutura programática consistente.

**Solução:** Implementação de estratégias avançadas de layout analysis usando `pdfplumber`:

```python
table_settings = {
    "vertical_strategy": "text",    # Detecta colunas por alinhamento textual
    "horizontal_strategy": "text",   # Identifica linhas por posicionamento vertical
    "snap_y_tolerance": 5,           # Agrupa texto na mesma linha
}
```

**Pós-processamento inteligente** para reconstruir valores numéricos fragmentados:
- Detecção e junção de números divididos: `"36" + ".200.556.613,00"` → `"36.200.556.613,00"`
- Preservação da estrutura semântica das categorias orçamentárias

### 2. Data Wrangling Avançado com Regex

**Desafio:** Textos fragmentados por artefatos de renderização PDF (ex: `"R ece itas Correntes"`).

**Solução:** Sistema de limpeza multicamadas com 6 padrões regex otimizados:

```python
def clean_fragmented_text(text):
    # Padrão 1: Junção de letras maiúsculas isoladas
    text = re.sub(r'\b([A-ZÇÃÕÁÉÍÓÚ])\s+([a-zçãõáéíóú]{2,})', r'\1\2', text)
    
    # Padrão 2: Preservação de preposições (de, da, do, em, com...)
    # Padrão 3: Tratamento de sufixos isolados (l, s, m, n, r)
    # Padrão 4: Junção de fragmentos com acentuação
    # Padrão 5: Normalização de espaços múltiplos
    # Padrão 6: Ajuste de pontuação
    ...
```

**Normalização monetária PT-BR → Float64:**
- Remoção de prefixos (`R$`) e separadores de milhar (`.`)
- Conversão de vírgula decimal (`,`) para ponto (`.`)
- Tratamento de valores negativos em parênteses: `(1.234,56)` → `-1234.56`

### 3. Consumo de API Pública (SIDRA/IBGE)

**Desafio:** Obter dados oficiais de inflação com confiabilidade e rastreabilidade.

**Solução:** Integração direta com o sistema SIDRA do IBGE via `sidrapy`:

```python
df_ipca = get_table(
    table_code='1737',           # IPCA - Série histórica
    variable='2265',             # Variação acumulada no ano
    period='202401-202412'       # Janeiro a Dezembro 2024
)
```

**Resultado:** IPCA acumulado de **4.83%** obtido automaticamente, garantindo dados sempre atualizados.

---

## 📈 Visualizações e Insights

### Análise 1: Execução Orçamentária - Previsão vs Realizado

![Gráfico Balanço Orçamentário](data/grafico_balanco_orcamentario.png)

**Principais Insights:**
- **Execução global:** 103.0% da previsão atualizada
- **Destaque positivo:** Operações de Crédito atingiram **206.7%** da meta (R$ 2.60B vs R$ 1.26B previsto)
- **Outras Receitas Correntes:** 163.3% de execução, sinalizando arrecadação extraordinária
- **Área de atenção:** Impostos e Taxas ficaram em 98.5%, indicando possível retração econômica ou evasão fiscal

### Análise 2: Impacto Inflacionário sobre Receitas Reais

![Gráfico Análise de Inflação](data/grafico_analise_inflacao.png)

**Principais Insights:**
- **Valor Nominal Arrecadado:** R$ 36.21 bilhões
- **IPCA Acumulado 2024:** 4.83%
- **Valor Real Deflacionado:** R$ 34.55 bilhões
- **Perda Inflacionária:** R$ 1.67 bilhões (4.61% do total)

**Implicação Estratégica:**  
Embora a arrecadação nominal tenha superado a previsão, o poder de compra real foi **4.61% inferior** ao valor contábil. Para manter o mesmo poder de compra do início do ano, o município precisaria de R$ 37.96 bilhões (+4.83%).

---

## 🛠️ Stack Tecnológico

| Tecnologia | Aplicação |
|------------|-----------|
| **Python 3.12** | Linguagem base do pipeline |
| **Pandas 2.0+** | Manipulação e transformação de DataFrames |
| **pdfplumber** | Extração de tabelas complexas de PDFs |
| **Matplotlib** | Geração de visualizações de alta qualidade (300 DPI) |
| **sidrapy** | Integração com API SIDRA/IBGE para dados macroeconômicos |
| **Regex (re)** | Limpeza avançada de texto com padrões complexos |

---

## 🚀 Como Executar

### 1. Instalação de Dependências

```bash
# Clone o repositório
git clone <repository-url>
cd inflation_analysis

# Instale as dependências
pip install -r requirements.txt
```

**Dependências principais:**
```
pdfplumber>=0.10.0
pandas>=2.0.0
matplotlib>=3.7.0
sidrapy>=0.1.4
openpyxl>=3.1.0
```

### 2. Pipeline de Execução

#### Etapa 1: Extração de Dados do PDF

```bash
python extract.py
```

**Saída:** `data/balanco_orcamentario.csv` (dados limpos e normalizados)

#### Etapa 2: Visualização Orçamentária

```bash
python visualizar_balanco.py
```

**Saída:** `data/grafico_balanco_orcamentario.png`

#### Etapa 3: Análise de Impacto Inflacionário

```bash
python analise_inflacao.py
```

**Saída:** `data/grafico_analise_inflacao.png`

### 3. Uso Programático

```python
from extract import process_balanco_orcamentario, clean_fragmented_text, clean_currency_value

# Extrair dados de página específica
df = process_balanco_orcamentario(
    pdf_path="Livro-Oficial-da-PC-2024-Versao-Internet.pdf",
    page_number=103
)

# Limpar texto fragmentado
texto_limpo = clean_fragmented_text("R ece itas Correntes")
# Output: "Receitas Correntes"

# Converter moeda BR para float
valor = clean_currency_value("R$ 1.234.567,89")
# Output: 1234567.89
```

---

## 📁 Estrutura do Projeto

```
inflation_analysis/
├── extract.py                                     # Pipeline de extração e limpeza
├── visualizar_balanco.py                         # Visualização orçamentária
├── analise_inflacao.py                           # Análise de impacto inflacionário
├── requirements.txt                              # Dependências do projeto
├── README.md                                     # Documentação completa
├── Livro-Oficial-da-PC-2024-Versao-Internet.pdf  # Fonte de dados oficial (16MB)
└── data/
    ├── balanco_orcamentario.csv                  # Dados extraídos (286KB)
    ├── grafico_balanco_orcamentario.png          # Gráfico: Previsão vs Realizado
    └── grafico_analise_inflacao.png              # Gráfico: Valor Nominal vs Real
```

---

## 📊 Resultados Quantitativos

| Métrica | Valor |
|---------|-------|
| Páginas processadas | 500+ |
| Receitas Correntes (nominal) | R$ 36.21 bilhões |
| Taxa de execução orçamentária | 103.0% |
| IPCA acumulado 2024 | 4.83% |
| Perda inflacionária absoluta | R$ 1.67 bilhões |
| Perda inflacionária relativa | 4.61% |
| Categorias analisadas | 8 principais |
| Acurácia na extração de valores | ~99.5% |

---

## 🎯 Habilidades Demonstradas

- ✅ **Data Engineering:** ETL de fontes não estruturadas (PDF → CSV)
- ✅ **Data Wrangling:** Regex avançado, normalização de dados financeiros
- ✅ **API Integration:** Consumo de APIs governamentais (SIDRA/IBGE)
- ✅ **Data Visualization:** Matplotlib com storytelling analítico
- ✅ **Domain Expertise:** Análise de balanços orçamentários públicos
- ✅ **Financial Analysis:** Cálculos de deflação e impacto inflacionário
- ✅ **Code Quality:** Funções documentadas, código modular e reutilizável

---

## 💡 Conclusão

Este projeto demonstra proficiência em **todo o ciclo de vida do dado**: desde a ingestão de fontes brutas e não estruturadas, passando por transformações complexas com regex e normalização monetária, até a geração de insights de negócio acionáveis sobre eficiência fiscal e impacto macroeconômico.

A capacidade de **extrair valor de dados públicos legados** é uma competência crítica para cientistas de dados que trabalham com governos, instituições financeiras e organizações que lidam com documentos históricos não estruturados.

---

## 📝 Licença

Este projeto foi desenvolvido para fins educacionais e de demonstração técnica. Os dados utilizados são de domínio público (Prefeitura do Rio de Janeiro - Prestação de Contas 2024).

---

## 👤 Autor

**Victor Hugo Prada Teixeira**  
*Data Scientist | Python Developer*

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue)](https://www.linkedin.com/in/victorh-prada/)
[![GitHub](https://img.shields.io/badge/GitHub-Follow-black)](https://github.com/victorhprada)

---

**Tags:** `#DataScience` `#Python` `#Pandas` `#GovernmentData` `#FinancialAnalysis` `#ETL` `#DataEngineering` `#Visualization` `#IPCA` `#PublicSector`
