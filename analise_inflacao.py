"""
Script para análise de inflação sobre o Balanço Orçamentário
Cruza dados de arrecadação com IPCA usando sidrapy
"""
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from sidrapy import get_table
from extract import clean_currency_value

# Configurar matplotlib
plt.rcParams['font.sans-serif'] = ['Arial', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False


def buscar_ipca_2024():
    """
    Busca IPCA acumulado de 2024 usando sidrapy
    Tabela 1737, Variável 2265 (IPCA - Variação acumulada no ano)
    """
    print("📊 Buscando dados do IPCA 2024 via SIDRA/IBGE...\n")
    
    try:
        # Tabela 1737: IPCA - Variação acumulada no ano
        # Variável 2265: IPCA - Variação acumulada no ano (%)
        df_ipca = get_table(
            table_code='1737',
            territorial_level='1',  # Brasil
            ibge_territorial_code='all',
            variable='2265',  # Variação acumulada no ano
            period='202401-202412'  # Janeiro a Dezembro de 2024
        )
        
        if df_ipca is None or df_ipca.empty:
            print("⚠️ Não foi possível obter dados do IPCA via API")
            print("   Usando valor estimado: 4.83% (projeção final 2024)\n")
            return 4.83
        
        # Pegar o valor mais recente (último mês disponível)
        # A coluna de valor pode ter nome 'V' ou 'Valor'
        valor_col = 'V' if 'V' in df_ipca.columns else 'Valor'
        
        # Converter para float e pegar o último valor
        df_ipca[valor_col] = pd.to_numeric(df_ipca[valor_col], errors='coerce')
        ipca_acumulado = df_ipca[valor_col].dropna().iloc[-1]
        
        print(f"✅ IPCA acumulado obtido: {ipca_acumulado:.2f}%\n")
        return ipca_acumulado
        
    except Exception as e:
        print(f"⚠️ Erro ao buscar IPCA via API: {e}")
        print("   Usando valor estimado: 4.83% (projeção final 2024)\n")
        return 4.83


def carregar_dados_orcamento():
    """
    Carrega dados do balanço orçamentário do CSV
    """
    print("📂 Carregando dados do balanço orçamentário...\n")
    
    # Tentar diferentes abordagens para ler o CSV
    try:
        # Abordagem 1: Usar dados extraídos do visualizar_balanco.py
        categorias_principais = [
            {
                'Categoria': 'Receitas Correntes',
                'Previsao': '36.200.556.613,00',
                'Realizado': '36.213.552.032,05'
            },
        ]
        
        df = pd.DataFrame(categorias_principais)
        df['Receitas_Realizadas'] = df['Realizado'].apply(clean_currency_value)
        
        receitas_correntes = df[df['Categoria'] == 'Receitas Correntes']['Receitas_Realizadas'].iloc[0]
        
        print(f"✅ Receitas Correntes carregadas: R$ {receitas_correntes:,.2f}\n")
        return receitas_correntes
        
    except Exception as e:
        print(f"❌ Erro ao carregar dados: {e}\n")
        return None


def calcular_valor_deflacionado(valor_nominal, inflacao_percentual):
    """
    Calcula o valor deflacionado (poder de compra do início do ano)
    
    Args:
        valor_nominal: Valor em reais nominais
        inflacao_percentual: Inflação acumulada em percentual (ex: 4.5 para 4.5%)
        
    Returns:
        Valor deflacionado em reais
    """
    indice_inflacao = 1 + (inflacao_percentual / 100)
    valor_real = valor_nominal / indice_inflacao
    return valor_real


def criar_grafico_comparativo(valor_nominal, valor_real, inflacao):
    """
    Cria gráfico de barras comparando valor nominal vs real
    """
    print("📊 Criando gráfico comparativo...\n")
    
    # Configurar figura
    fig, ax = plt.subplots(figsize=(10, 7))
    
    # Dados
    categorias = ['Valor Nominal\nArrecadado', 'Valor Real\n(corrigido pela inflação)']
    valores = [valor_nominal, valor_real]
    cores = ['#3498db', '#e74c3c']  # Azul para nominal, Vermelho para real
    
    # Criar barras
    bars = ax.bar(categorias, valores, color=cores, alpha=0.85, 
                   edgecolor='black', linewidth=1.5, width=0.6)
    
    # Adicionar valores nas barras
    for bar, valor in zip(bars, valores):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'R$ {valor/1e9:.2f}B',
                ha='center', va='bottom', fontsize=14, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white', 
                         edgecolor='black', alpha=0.9, linewidth=1.5))
    
    # Adicionar linha mostrando a perda
    perda = valor_nominal - valor_real
    y_line = valor_real
    ax.plot([0, 1], [y_line, y_line], 'k--', linewidth=2, alpha=0.5)
    
    # Adicionar anotação da perda
    mid_x = 0.5
    ax.annotate(f'Perda Inflacionária:\nR$ {perda/1e9:.2f}B ({inflacao:.2f}%)',
                xy=(mid_x, y_line), xytext=(mid_x, y_line + valor_nominal * 0.05),
                ha='center', fontsize=11, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.8', facecolor='yellow', 
                         edgecolor='red', alpha=0.9, linewidth=2),
                arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0', 
                               color='red', lw=2))
    
    # Configurar eixos
    ax.set_ylabel('Valor (R$ Bilhões)', fontsize=13, fontweight='bold', labelpad=10)
    ax.set_title('Impacto da Inflação sobre Receitas Correntes\n' +
                 'Prefeitura do Rio de Janeiro - Exercício 2024',
                 fontsize=14, fontweight='bold', pad=20)
    
    # Formatar eixo Y
    y_formatter = plt.FuncFormatter(lambda x, p: f'R$ {x/1e9:.1f}B')
    ax.yaxis.set_major_formatter(y_formatter)
    ax.tick_params(axis='both', labelsize=11)
    
    # Grid e estilo
    ax.grid(axis='y', alpha=0.3, linestyle='--', linewidth=0.8)
    ax.set_facecolor('#f9f9f9')
    ax.set_ylim(0, valor_nominal * 1.15)
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar gráfico
    output_path = 'data/grafico_analise_inflacao.png'
    plt.savefig(output_path, dpi=300, bbox_inches='tight', facecolor='white')
    print(f"✅ Gráfico salvo em: {output_path}\n")
    
    # Tentar mostrar
    try:
        plt.show()
    except:
        print("💡 Para visualizar o gráfico, abra: data/grafico_analise_inflacao.png\n")


def imprimir_resumo(valor_nominal, valor_real, inflacao):
    """
    Imprime resumo comparativo detalhado
    """
    perda_inflacionaria = valor_nominal - valor_real
    perda_percentual = (perda_inflacionaria / valor_nominal) * 100
    
    print("="*90)
    print(" " * 25 + "ANÁLISE DE IMPACTO INFLACIONÁRIO")
    print(" " * 20 + "Receitas Correntes - Rio de Janeiro 2024")
    print("="*90)
    
    print(f"\n{'Indicador':<45} {'Valor':>20} {'% Relativo':>15}")
    print("-"*90)
    
    print(f"{'💰 Valor Nominal Arrecadado':<45} R$ {valor_nominal:>17,.2f} {'100.00%':>15}")
    print(f"{'📊 Inflação Acumulada no Período (IPCA)':<45} {inflacao:>19.2f}% {'-':>15}")
    print(f"{'💵 Valor Real (poder de compra início do ano)':<45} R$ {valor_real:>17,.2f} {(valor_real/valor_nominal*100):>14.2f}%")
    print(f"{'📉 Perda Inflacionária (em Reais)':<45} R$ {perda_inflacionaria:>17,.2f} {perda_percentual:>14.2f}%")
    
    print("-"*90)
    
    # Análise adicional
    print("\n📌 INTERPRETAÇÃO:")
    print(f"   • Embora o município tenha arrecadado R$ {valor_nominal/1e9:.2f} bilhões,")
    print(f"   • O poder de compra real foi de apenas R$ {valor_real/1e9:.2f} bilhões")
    print(f"   • Perda de {perda_percentual:.2f}% devido à inflação de {inflacao:.2f}%")
    print(f"   • Em valores absolutos: R$ {perda_inflacionaria/1e9:.2f} bilhões perdidos")
    
    print("\n💡 CONCLUSÃO:")
    if inflacao > 5:
        print(f"   A inflação de {inflacao:.2f}% teve impacto SIGNIFICATIVO nas receitas reais.")
    elif inflacao > 3:
        print(f"   A inflação de {inflacao:.2f}% teve impacto MODERADO nas receitas reais.")
    else:
        print(f"   A inflação de {inflacao:.2f}% teve impacto CONTROLADO nas receitas reais.")
    
    print(f"   O município precisaria arrecadar R$ {valor_nominal/1e9:.2f}B + {inflacao:.2f}%")
    print(f"   (= R$ {(valor_nominal * (1 + inflacao/100))/1e9:.2f}B) para manter o mesmo poder de compra.")
    
    print("\n" + "="*90)


def main():
    """
    Função principal
    """
    print("\n" + "="*90)
    print(" " * 28 + "ANÁLISE DE INFLAÇÃO")
    print(" " * 20 + "Balanço Orçamentário vs IPCA 2024")
    print("="*90 + "\n")
    
    # 1. Buscar IPCA
    inflacao = buscar_ipca_2024()
    
    if inflacao is None:
        print("❌ Não foi possível obter dados de inflação\n")
        return
    
    # 2. Carregar dados orçamentários
    valor_nominal = carregar_dados_orcamento()
    
    if valor_nominal is None:
        print("❌ Não foi possível carregar dados orçamentários\n")
        return
    
    # 3. Calcular valor deflacionado
    print(f"🔢 Calculando valor deflacionado (inflação: {inflacao:.2f}%)...\n")
    valor_real = calcular_valor_deflacionado(valor_nominal, inflacao)
    
    # 4. Imprimir resumo
    imprimir_resumo(valor_nominal, valor_real, inflacao)
    
    # 5. Criar gráfico
    criar_grafico_comparativo(valor_nominal, valor_real, inflacao)
    
    print("\n✅ Análise concluída com sucesso!\n")


if __name__ == "__main__":
    main()

