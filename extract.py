import pdfplumber
import pandas as pd
import re
from pathlib import Path


def clean_fragmented_text(text):
    """
    Remove espaços extras entre letras de uma mesma palavra fragmentada,
    mas mantém espaços entre palavras diferentes.
    
    Args:
        text: String com possíveis fragmentações (ex: "R ece itas Correntes")
        
    Returns:
        str: Texto limpo (ex: "Receitas Correntes")
    
    Exemplos:
        >>> clean_fragmented_text("R ece itas Correntes (I)")
        "Receitas Correntes (I)"
        >>> clean_fragmented_text("Receita Patrimonia l")
        "Receita Patrimonial"
        >>> clean_fragmented_text("Transferências Co rrentes")
        "Transferências Correntes"
    """
    if not text or not isinstance(text, str):
        return text
    
    # Lista de preposições/artigos comuns que NÃO devem ser colados
    palavras_preservar = {'de', 'da', 'do', 'em', 'com', 'para', 'por', 'dos', 'das', 
                          'e', 'a', 'o', 'as', 'os', 'no', 'na', 'nos', 'nas', 'ao', 'aos'}
    
    # Padrão 1: Remove espaço entre letra maiúscula isolada e continuação
    # Ex: "R ece" -> "Rece", "E mpréstimos" -> "Empréstimos"
    text = re.sub(r'\b([A-ZÇÃÕÁÉÍÓÚ])\s+([a-zçãõáéíóú]{2,})', r'\1\2', text)
    
    # Padrão 1b: Remove espaços entre palavras todas maiúsculas fragmentadas
    # Ex: "RECEIT AS" -> "RECEITAS", mas preserva "DAS" como palavra separada
    def merge_uppercase(match):
        word1, word2 = match.group(1), match.group(2)
        # Preservar palavras maiúsculas comuns curtas
        if word2.upper() in {'DAS', 'DOS', 'DE', 'DA', 'DO', 'E', 'A', 'O'}:
            return match.group(0)
        # Juntar se a primeira palavra for fragmento (até 6 letras)
        if len(word1) <= 6:
            return word1 + word2
        return match.group(0)
    
    text = re.sub(r'\b([A-ZÇÃÕÁÉÍÓÚ]+)\s+([A-ZÇÃÕÁÉÍÓÚ]+)\b', merge_uppercase, text)
    
    # Padrão 2: Remove espaço entre fragmentos que começam com minúscula
    # Ex: "ece itas" -> "eceitas", "contrib uições" -> "contribuições"
    # Mas NÃO quando a segunda palavra é uma preposição comum
    def merge_lowercase(match):
        word2 = match.group(2).lower()
        if word2 in palavras_preservar:
            return match.group(0)  # Preserva o espaço
        return match.group(1) + match.group(2)
    
    text = re.sub(r'([a-zçãõáéíóú]{3,})\s+([a-zçãõáéíóú]{2,})', merge_lowercase, text)
    
    # Padrão 3: Remove espaço entre fragmento de 2 letras e continuação
    # quando NÃO for uma preposição comum
    # Ex: "Co rrentes" -> "Correntes", mas preserva "de ..."
    def replace_fragment(match):
        fragment = match.group(1).lower()
        if fragment in palavras_preservar:
            return match.group(0)  # Preserva o espaço
        return match.group(1) + match.group(2)
    
    text = re.sub(r'\b([A-Za-zÇçÃãÕõÁáÉéÍíÓóÚú]{2})\s+([a-zçãõáéíóú]{2,})', replace_fragment, text)
    
    # Padrão 4: Remove espaço antes de sufixos isolados (letra única no final)
    # Ex: "Patrimonia l" -> "Patrimonial", "serviço s" -> "serviços"
    text = re.sub(r'([a-zçãõáéíóú]{3,}[aeiouãõ])\s+([lsrnm])\b', r'\1\2', text, flags=re.IGNORECASE)
    
    # Padrão 5: Remove espaço entre fragmentos com acento
    # Ex: "Cré dito" -> "Crédito", mas preserva "ção de" -> "ção de"
    def merge_accented(match):
        next_word = match.group(2).lower()
        if next_word in palavras_preservar:
            return match.group(0)  # Preserva o espaço
        return match.group(1) + match.group(2)
    
    text = re.sub(r'\b([A-Za-zÇçÃãÕõÁáÉéÍíÓóÚú]+[áéíóúãõâêô])\s+([a-zçãõáéíóú]{2,})', merge_accented, text)
    
    # Padrão 6: Remove espaços extras (múltiplos espaços para um único)
    text = re.sub(r'\s+', ' ', text)
    
    # Remove espaços antes de pontuação
    text = re.sub(r'\s+([,.:;!?()])', r'\1', text)
    
    # Remove espaços após pontuação de abertura
    text = re.sub(r'([(])\s+', r'\1', text)
    
    return text.strip()


def clean_currency_value(value):
    """
    Limpa valores monetários brasileiros e converte para float.
    Remove 'R$', pontos de milhar e converte vírgula em ponto decimal.
    
    Args:
        value: String contendo valor monetário
        
    Returns:
        float: Valor numérico limpo
    """
    if pd.isna(value) or value is None or value == '':
        return None
    
    # Converte para string se não for
    value_str = str(value)
    
    # Remove 'R$', espaços e outros caracteres não numéricos (exceto vírgula, ponto e sinal negativo)
    value_str = value_str.replace('R$', '').strip()
    
    # Remove espaços
    value_str = value_str.replace(' ', '')
    
    # Remove pontos de milhar
    value_str = value_str.replace('.', '')
    
    # Substitui vírgula por ponto (decimal)
    value_str = value_str.replace(',', '.')
    
    # Remove parênteses (indicando valores negativos) e adiciona sinal negativo
    if '(' in value_str and ')' in value_str:
        value_str = '-' + value_str.replace('(', '').replace(')', '')
    
    # Tenta converter para float
    try:
        return float(value_str)
    except ValueError:
        return None


def find_balanco_orcamentario_page(pdf_path):
    """
    Encontra a página que contém "Balanço Orçamentário" com dados reais (não apenas índice).
    
    Args:
        pdf_path: Caminho para o arquivo PDF
        
    Returns:
        int: Número da página (índice baseado em 0) ou None se não encontrar
    """
    with pdfplumber.open(pdf_path) as pdf:
        candidates = []
        
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text and 'Balanço Orçamentário' in text:
                # Verificar se a página tem dados reais (valores monetários e estrutura de tabela)
                has_currency = 'R$' in text or any(x in text for x in ['.000,00', '.000.000,00'])
                has_receitas = 'RECEITAS ORÇAMENTÁRIAS' in text or 'Receitas Correntes' in text
                has_despesas = 'DESPESAS ORÇAMENTÁRIAS' in text or 'Despesas Correntes' in text
                
                # Calcular score da página
                score = 0
                if has_currency:
                    score += 2
                if has_receitas:
                    score += 3
                if has_despesas:
                    score += 3
                if 'Consolidado' in text:
                    score += 1
                    
                candidates.append((i, score, i + 1))  # (índice, score, número da página)
        
        if not candidates:
            print("✗ 'Balanço Orçamentário' não encontrado no PDF")
            return None
        
        # Ordenar por score (maior primeiro) e pegar a melhor
        candidates.sort(key=lambda x: x[1], reverse=True)
        best_page_idx, best_score, best_page_num = candidates[0]
        
        print(f"✓ 'Balanço Orçamentário' encontrado na página {best_page_num} (score: {best_score})")
        
        # Mostrar outras páginas candidatas se houver
        if len(candidates) > 1:
            print(f"  Outras páginas com Balanço Orçamentário: {[p[2] for p in candidates[1:6]]}")
        
        return best_page_idx
    
    print("✗ 'Balanço Orçamentário' não encontrado no PDF")
    return None


def extract_table_from_page(pdf_path, page_number):
    """
    Extrai tabela da página especificada.
    
    Args:
        pdf_path: Caminho para o arquivo PDF
        page_number: Número da página (índice baseado em 0)
        
    Returns:
        list: Tabela extraída como lista de listas
    """
    with pdfplumber.open(pdf_path) as pdf:
        page = pdf.pages[page_number]
        
        # Mudança: Tentando extrair tabelas ignorando as linhas e focando no alinhamento do texto
        table_settings = {
            "vertical_strategy": "text", 
            "horizontal_strategy": "text",
            "snap_y_tolerance": 5,  # Ajuda a agrupar texto na mesma linha
        }
        
        tables = page.extract_tables(table_settings=table_settings)
        
        if not tables:
            # Se ainda falhar, vamos tentar ler o texto bruto apenas para ver o que vem
            print("✗ Nenhuma tabela encontrada na página")
            print("\nDebug: Primeiros 500 caracteres do texto bruto da página:")
            print("-" * 60)
            print(page.extract_text()[:500])
            print("-" * 60)
            return None
        
        print(f"✓ {len(tables)} tabela(s) encontrada(s) na página")
        
        # Retorna a maior tabela (geralmente é a principal)
        largest_table = max(tables, key=lambda t: len(t) if t else 0)
        
        # Pós-processamento: juntar colunas fragmentadas
        cleaned_table = []
        for row in largest_table:
            if row:
                # Etapa 1: Juntar números fragmentados (ex: "36" + ".200.556.613,00")
                temp_row = []
                i = 0
                
                while i < len(row):
                    cell = str(row[i]).strip() if row[i] else ""
                    
                    # Verificar se próxima célula completa um número
                    if i + 1 < len(row):
                        next_cell = str(row[i + 1]).strip() if row[i + 1] else ""
                        
                        # Se célula atual é só dígitos e próxima começa com ponto seguido de dígitos
                        if (cell.isdigit() and next_cell.startswith('.') and 
                            any(c.isdigit() for c in next_cell)):
                            temp_row.append(cell + next_cell)
                            i += 2
                            continue
                    
                    temp_row.append(cell)
                    i += 1
                
                # Etapa 2: Juntar colunas de texto fragmentadas no início
                # até encontrar a primeira coluna com valores monetários
                cleaned_row = []
                text_parts = []
                found_first_number = False
                
                for cell in temp_row:
                    cell_str = str(cell).strip()
                    
                    # Detectar se é um valor monetário ou número
                    is_monetary = (cell_str and 
                                 (cell_str.replace('.', '').replace(',', '').replace('-', '').replace('(', '').replace(')', '').replace(' ', '').isdigit() 
                                  or cell_str in ['-', '(a)', '(b)', '(c)', 'd = (c-b)']
                                  or (cell_str.startswith('(') and cell_str.endswith(')') and any(c.isdigit() for c in cell_str))
                                  or (',' in cell_str and any(c.isdigit() for c in cell_str))))
                    
                    if is_monetary or found_first_number:
                        # Finalizar texto acumulado
                        if text_parts and not found_first_number:
                            cleaned_row.append(' '.join(text_parts))
                            text_parts = []
                            found_first_number = True
                        
                        # Adicionar valor monetário
                        cleaned_row.append(cell_str)
                    else:
                        # Acumular texto
                        if cell_str:
                            text_parts.append(cell_str)
                        elif text_parts:  # Célula vazia mas já temos texto
                            text_parts.append(cell_str)
                
                # Adicionar texto restante
                if text_parts:
                    cleaned_row.append(' '.join(text_parts))
                
                cleaned_table.append(cleaned_row)
        
        return cleaned_table


def clean_dataframe_columns(df):
    """
    Limpa os nomes das colunas do DataFrame e os valores de texto.
    
    Args:
        df: DataFrame do pandas
        
    Returns:
        DataFrame: DataFrame com nomes de colunas e textos limpos
    """
    # Limpar nomes das colunas - remover espaços extras
    df.columns = [' '.join(str(col).split()) for col in df.columns]
    
    # Aplicar limpeza de texto fragmentado nas colunas de texto (object/string)
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].apply(lambda x: clean_fragmented_text(str(x)) if str(x).strip() not in ['', 'None', 'nan'] else x)
    
    return df


def process_balanco_orcamentario(pdf_path, output_csv=None, page_number=None):
    """
    Processa o PDF, extrai o Balanço Orçamentário e retorna um DataFrame limpo.
    
    Args:
        pdf_path: Caminho para o arquivo PDF
        output_csv: (Opcional) Caminho para salvar o CSV de saída
        page_number: (Opcional) Número específico da página (1-based). Se None, busca automaticamente.
        
    Returns:
        DataFrame: DataFrame com dados do Balanço Orçamentário processados
    """
    print(f"\n{'='*60}")
    print(f"Processando: {Path(pdf_path).name}")
    print(f"{'='*60}\n")
    
    # 1. Encontrar a página com Balanço Orçamentário
    if page_number is not None:
        print(f"1. Usando página especificada: {page_number}")
        page_num = page_number - 1  # Converter para índice 0-based
    else:
        print("1. Buscando página com 'Balanço Orçamentário'...")
        page_num = find_balanco_orcamentario_page(pdf_path)
    
    if page_num is None:
        print("\n✗ Processamento interrompido: página não encontrada")
        return None
    
    # 2. Extrair tabela da página
    print(f"\n2. Extraindo tabela da página {page_num + 1}...")
    table_data = extract_table_from_page(pdf_path, page_num)
    
    if not table_data:
        print("\n✗ Processamento interrompido: tabela não encontrada")
        return None
    
    # 3. Converter para DataFrame
    print(f"\n3. Convertendo para DataFrame...")
    
    # Normalizar número de colunas (usar o máximo)
    max_cols = max(len(row) for row in table_data)
    normalized_data = []
    for row in table_data:
        # Preencher com valores vazios se necessário
        normalized_row = row + [''] * (max_cols - len(row))
        normalized_data.append(normalized_row)
    
    df = pd.DataFrame(normalized_data[1:], columns=normalized_data[0])
    print(f"✓ DataFrame criado com {len(df)} linhas e {len(df.columns)} colunas")
    
    # 4. Limpar nomes das colunas
    print("\n4. Limpando nomes das colunas...")
    df = clean_dataframe_columns(df)
    print(f"✓ Colunas: {list(df.columns)}")
    
    # 5. Limpar valores monetários
    print("\n5. Limpando valores monetários...")
    numeric_cols_count = 0
    for col in df.columns:
        # Identifica colunas que contêm valores monetários
        sample_value = df[col].dropna().astype(str).iloc[0] if not df[col].dropna().empty else ""
        
        if 'R$' in sample_value or any(char.isdigit() for char in sample_value):
            # Aplica limpeza se parecer conter valores numéricos
            try:
                df[col] = df[col].apply(clean_currency_value)
                numeric_cols_count += 1
            except:
                pass
    
    print(f"✓ {numeric_cols_count} coluna(s) numérica(s) processada(s)")
    
    # 6. Salvar CSV se solicitado
    if output_csv:
        print(f"\n6. Salvando CSV...")
        df.to_csv(output_csv, index=False, encoding='utf-8-sig')
        print(f"✓ Arquivo salvo: {output_csv}")
    
    print(f"\n{'='*60}")
    print(f"✓ Processamento concluído com sucesso!")
    print(f"{'='*60}\n")
    
    return df


def main():
    """
    Função principal que executa a extração.
    """
    # Caminhos dos arquivos
    pdf_path = "Livro-Oficial-da-PC-2024-Versao-Internet.pdf"
    output_csv = "data/balanco_orcamentario.csv"
    
    # Verifica se o PDF existe
    if not Path(pdf_path).exists():
        print(f"✗ Erro: Arquivo '{pdf_path}' não encontrado!")
        return
    
    # Processa o PDF
    # Página 103 contém o Balanço Orçamentário Consolidado com melhor estrutura
    df = process_balanco_orcamentario(pdf_path, output_csv, page_number=103)
    
    # Exibe preview dos dados
    if df is not None:
        print("\nPreview dos dados extraídos:")
        print("-" * 60)
        print(df.head(10))
        print(f"\n... ({len(df)} linhas no total)")
        
        print("\nInformações do DataFrame:")
        print("-" * 60)
        print(df.info())


if __name__ == "__main__":
    main()

