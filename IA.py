import json
import os
import random
import time
import numpy as np
import requests

URL_OLLAMA_CHAT = "http://localhost:11434/api/chat"
URL_OLLAMA_PS = "http://localhost:11434/api/ps"
URL_OLLAMA_TAGS = "http://localhost:11434/api/tags"

# ==============================================================================
# >>> ALTERE AQUI PARA INCLUIR OU MUDAR OS MODELOS DE IA <<<
# Adicione, remova ou substitua os nomes dos modelos na lista abaixo
# (use o comando 'ollama list' no terminal para conferir os nomes exatos):
# ==============================================================================
MODELOS = ["gemma4:e4b"]
# ==============================================================================

ACOES = ["PETR4", "VALE3", "ITUB4", "BBDC4", "WEGE3"]
MATRIZ_PRECOS = np.array(
    [
        [36.10, 36.45, 36.30, 36.80, 37.15, 37.50],
        [61.20, 60.80, 59.90, 60.10, 59.50, 58.95],
        [32.00, 32.15, 32.40, 32.35, 32.60, 32.90],
        [14.10, 14.25, 14.05, 14.30, 14.45, 14.60],
        [52.40, 52.90, 53.10, 52.80, 53.50, 54.10],
    ],
    dtype=float,
)


def obter_memoria_modelo(modelo: str) -> str:
    for url in (URL_OLLAMA_PS, URL_OLLAMA_TAGS):
        try:
            resp = requests.get(url, timeout=10)
            if resp.ok:
                for item in resp.json().get("models", []):
                    if item.get("name") == modelo or item.get("model") == modelo:
                        tamanho_bytes = item.get("size", 0)
                        if tamanho_bytes > 0:
                            return f"{tamanho_bytes / (1024 ** 3):.2f} GB"
        except Exception:
            pass
    return "N/D"


def descarregar_modelo(modelo: str) -> None:
    try:
        requests.post(
            URL_OLLAMA_CHAT,
            json={"model": modelo, "keep_alive": 0},
            timeout=30,
        )
    except Exception:
        pass


def solicitar_acoes(total_acoes: int) -> list[int]:
    while True:
        entrada_qtd = input(f"Quantas ações deseja ler? (1 a {total_acoes}): ").strip()
        if entrada_qtd.isdigit() and 1 <= int(entrada_qtd) <= total_acoes:
            qtd = int(entrada_qtd)
            break
        print(f"Valor inválido. Digite um número entre 1 e {total_acoes}.")

    while True:
        entrada_modo = input("Modo de seleção ([1] Sequencial / [2] Aleatória): ").strip().lower()
        if entrada_modo in ("1", "s", "sequencial"):
            return list(range(qtd))
        if entrada_modo in ("2", "a", "aleatoria", "aleatória", "aleatorio", "aleatório"):
            return random.sample(range(total_acoes), qtd)
        print("Opção inválida. Digite 1 para Sequencial ou 2 para Aleatória.")


def prever_com_modelo(serie_historica: list[float], nome_acao: str, modelo: str) -> dict:
    # ==========================================================================
    # >>> ALTERE AQUI O PROMPT ENVIADO PARA A IA <<<
    # Modifique o texto abaixo para ajustar as instruções de análise e previsão.
    # Mantenha {nome_acao} e {serie_historica} para enviar os dados da matriz:
    # ==========================================================================
    prompt = (
        f"Você é um analista quantitativo. Analise a série temporal de preços da ação {nome_acao}, "
        f"ordenada do valor mais antigo para o mais recente:\n"
        f"{serie_historica}\n\n"
        f"Com base na tendência, variação recente e momentum dessa sequência, "
        f"estime qual será o próximo valor numérico imediato."
    )
    # ==========================================================================

    esquema_saida = {
        "type": "object",
        "properties": {
            "proximo_valor_previsto": {"type": "number"},
            "tendencia": {"type": "string", "enum": ["alta", "baixa", "lateral"]},
            "justificativa": {"type": "string"},
        },
        "required": ["proximo_valor_previsto", "tendencia", "justificativa"],
    }

    payload = {
        "model": modelo,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "format": esquema_saida,
        "keep_alive": "2m",
        "options": {
            "temperature": 0.0,
            "num_ctx": 2048,
        },
    }

    inicio = time.perf_counter()
    resposta = requests.post(URL_OLLAMA_CHAT, json=payload, timeout=300)
    resposta.raise_for_status()
    tempo_execucao = time.perf_counter() - inicio

    dados = json.loads(resposta.json()["message"]["content"])
    dados["tempo_segundos"] = round(tempo_execucao, 2)
    dados["memoria_usada"] = obter_memoria_modelo(modelo)
    return dados


def executar_previsoes() -> None:
    indices_escolhidos = solicitar_acoes(MATRIZ_PRECOS.shape[0])
    os.system("cls" if os.name == "nt" else "clear")

    print("IAs utilizadas:")
    for modelo in MODELOS:
        print(f"- {modelo}")

    print("\nAções selecionadas:")
    for idx in indices_escolhidos:
        print(f"- {ACOES[idx]}")
    print()

    resultados_por_ordem = {}

    for i, modelo in enumerate(MODELOS):
        if i > 0:
            time.sleep(3)

        for ordem, idx in enumerate(indices_escolhidos):
            nome_acao = ACOES[idx]
            linha_completa = MATRIZ_PRECOS[idx].tolist()
            serie_enviada = linha_completa[:-1]
            valor_real = linha_completa[-1]

            try:
                res = prever_com_modelo(serie_enviada, nome_acao, modelo)
                valor_previsto = float(res["proximo_valor_previsto"])
                precisao = (valor_real / valor_previsto) * 100 if valor_previsto != 0 else 0.0

                resultados_por_ordem[(ordem, i)] = {
                    "acao": nome_acao,
                    "modelo": modelo,
                    "previsto": f"R$ {valor_previsto:.2f}",
                    "real": f"R$ {valor_real:.2f}",
                    "precisao": f"{precisao:.2f}%",
                    "tempo": f"{res['tempo_segundos']:.2f}s",
                    "memoria": res["memoria_usada"],
                }
            except Exception:
                resultados_por_ordem[(ordem, i)] = {
                    "acao": nome_acao,
                    "modelo": modelo,
                    "previsto": "ERRO",
                    "real": f"R$ {valor_real:.2f}",
                    "precisao": "ERRO",
                    "tempo": "ERRO",
                    "memoria": "ERRO",
                }

        descarregar_modelo(modelo)

    col_acao = "Ação"
    col_nome = "nome das IA's"
    col_previsto = "Valor previsto"
    col_real = "Valor real"
    col_precisao = "Porcentagem de precisão"
    col_tempo = "tempo de processamento"
    col_memoria = "memoria usada"

    cabecalho = (
        f"{col_acao:<8} | "
        f"{col_nome:<20} | "
        f"{col_previsto:>14} | "
        f"{col_real:>12} | "
        f"{col_precisao:>23} | "
        f"{col_tempo:>22} | "
        f"{col_memoria:>13}"
    )
    print(cabecalho)
    print("-" * len(cabecalho))

    for ordem in range(len(indices_escolhidos)):
        for i in range(len(MODELOS)):
            item = resultados_por_ordem[(ordem, i)]
            print(
                f"{item['acao']:<8} | "
                f"{item['modelo']:<20} | "
                f"{item['previsto']:>14} | "
                f"{item['real']:>12} | "
                f"{item['precisao']:>23} | "
                f"{item['tempo']:>22} | "
                f"{item['memoria']:>13}"
            )


if __name__ == "__main__":
    executar_previsoes()