from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
CAMINHO_NPZ = BASE_DIR / "DataBase" / "matrizes_acoes.npz"
CAMINHO_JSON = BASE_DIR / "DataBase" / "nomes_acoes.json"

# ==============================================================================
# >>> ALTERE AQUI O TIPO DE DADO DA MATRIZ <<<
# Opções de CAMPO_MATRIZ: "fechamento", "abertura", "maxima", "minima", "volume"
# ==============================================================================
CAMPO_MATRIZ = "fechamento"
# ==============================================================================


def _validar_data(texto: str) -> str | None:
    try:
        date.fromisoformat(texto)
        return texto
    except ValueError:
        return None


def solicitar_periodo(datas: np.ndarray, total_pregoes: int) -> tuple[slice | np.ndarray, str]:
    tem_datas = len(datas) == total_pregoes and total_pregoes > 0

    print("\n" + "=" * 65)
    print("SELEÇÃO DE PERÍODO DA MATRIZ")
    if tem_datas:
        print(f"Disponível: {datas[0]} até {datas[-1]} ({total_pregoes} pregões)")
    else:
        print(f"Disponível: {total_pregoes} pregões")
    print("=" * 65)
    print("[1] Últimos N pregões (ex: 30, 60, 100)")
    if tem_datas:
        print("[2] Intervalo de datas (AAAA-MM-DD até AAAA-MM-DD)")
        print("[3] Todo o período")
    else:
        print("[2] Todo o período")

    while True:
        opcao = input("Escolha uma opção: ").strip()

        if opcao == "1":
            while True:
                entrada = input(f"Quantidade de últimos pregões (2 a {total_pregoes}): ").strip()
                if entrada.isdigit() and 2 <= int(entrada) <= total_pregoes:
                    qtd = int(entrada)
                    recorte = slice(total_pregoes - qtd, total_pregoes)
                    if tem_datas:
                        desc = f"{datas[-qtd]} até {datas[-1]} ({qtd} pregões)"
                    else:
                        desc = f"Últimos {qtd} pregões"
                    return recorte, desc
                print(f"Valor inválido. Digite um número entre 2 e {total_pregoes}.")

        elif opcao == "2" and tem_datas:
            while True:
                ini = _validar_data(input(f"Data inicial (AAAA-MM-DD, mín {datas[0]}): ").strip())
                fim = _validar_data(input(f"Data final   (AAAA-MM-DD, máx {datas[-1]}): ").strip())

                if not ini or not fim:
                    print("Formato inválido. Use AAAA-MM-DD (ex: 2025-01-01).")
                    continue
                if ini > fim:
                    print("A data inicial não pode ser maior que a data final.")
                    continue

                mascara = (datas >= ini) & (datas <= fim)
                qtd = int(mascara.sum())
                if qtd < 2:
                    print("O intervalo precisa conter pelo menos 2 pregões. Tente novamente.")
                    continue

                datas_filtradas = datas[mascara]
                desc = f"{datas_filtradas[0]} até {datas_filtradas[-1]} ({qtd} pregões)"
                return mascara, desc

        elif (opcao == "3" and tem_datas) or (opcao == "2" and not tem_datas):
            recorte = slice(0, total_pregoes)
            if tem_datas:
                desc = f"{datas[0]} até {datas[-1]} ({total_pregoes} pregões)"
            else:
                desc = f"Todo o período ({total_pregoes} pregões)"
            return recorte, desc

        else:
            print("Opção inválida. Tente novamente.")


def _carregar_com_metadados(
    campo: str = CAMPO_MATRIZ,
    ultimos_dias: int | None = None,
) -> dict:
    if not CAMINHO_NPZ.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {CAMINHO_NPZ}")

    with np.load(CAMINHO_NPZ, allow_pickle=False) as dados:
        if campo not in dados.files:
            raise KeyError(f"Campo '{campo}' não existe no .npz. Disponíveis: {dados.files}")

        chaves = [k for k in dados.files if k not in ("datas", "acoes")]
        matriz_bruta = np.array(dados[campo], dtype=float)
        datas = np.array(dados["datas"], dtype=str) if "datas" in dados.files else np.array([], dtype=str)

        if "acoes" in dados.files:
            acoes = [str(a) for a in dados["acoes"].tolist()]
        elif CAMINHO_JSON.exists():
            with open(CAMINHO_JSON, encoding="utf-8") as f:
                mapa = json.load(f)
            acoes = [mapa[str(i)] for i in range(len(mapa))]
        else:
            acoes = [f"ACAO_{i}" for i in range(matriz_bruta.shape[0])]

    total_pregoes = matriz_bruta.shape[1]

    if ultimos_dias is not None:
        qtd = min(ultimos_dias, total_pregoes)
        recorte = slice(total_pregoes - qtd, total_pregoes)
        descricao_periodo = (
            f"{datas[-qtd]} até {datas[-1]} ({qtd} pregões)"
            if len(datas) == total_pregoes
            else f"Últimos {qtd} pregões"
        )
    else:
        recorte, descricao_periodo = solicitar_periodo(datas, total_pregoes)

    matriz_filtrada = np.round(matriz_bruta[:, recorte], 2)
    datas_filtradas = datas[recorte] if len(datas) == total_pregoes else datas

    return {
        "acoes": acoes,
        "matriz": matriz_filtrada,
        "datas_filtradas": datas_filtradas,
        "datas_completas": datas,
        "shape_original": matriz_bruta.shape,
        "chaves": chaves,
        "descricao_periodo": descricao_periodo,
    }


def carregar_matriz(
    campo: str = CAMPO_MATRIZ,
    ultimos_dias: int | None = None,
) -> tuple[list[str], np.ndarray]:
    info = _carregar_com_metadados(campo=campo, ultimos_dias=ultimos_dias)
    return info["acoes"], info["matriz"]


def visualizar_matriz() -> None:
    info = _carregar_com_metadados(campo=CAMPO_MATRIZ)
    acoes = info["acoes"]
    matriz_formatada = info["matriz"]
    shape_orig = info["shape_original"]
    qtd_exibida = min(100, matriz_formatada.shape[1])

    print("\n" + "=" * 65)
    print(f"Arquivo carregado : {CAMINHO_NPZ}")
    print(f"Matrizes no .npz  : {info['chaves']}")
    print(f"Campo selecionado : {CAMPO_MATRIZ}")
    print(f"Shape original    : {shape_orig[0]} ações x {shape_orig[1]} pregões")
    print(f"Período escolhido : {info['descricao_periodo']}")
    print(f"Shape para IA.py  : {matriz_formatada.shape[0]} ações x {matriz_formatada.shape[1]} pregões")
    print("=" * 65)
    print(f"\nÚltimos valores carregados (até 100 — exibindo {qtd_exibida} por ação):\n")

    for i, acao in enumerate(acoes):
        amostra = matriz_formatada[i, -100:].tolist()
        print(f"Linha {i} | {acao} ({len(amostra)} valores):")
        print(f"  {amostra}\n")


if __name__ == "__main__":
    visualizar_matriz()