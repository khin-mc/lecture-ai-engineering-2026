"""第6回: 用語集と各回の要点を MCP サーバーとして公開する。

使い方:
    uv run python -m app.mcp_agent --list-tools     # このサーバーが公開するツールを一覧する（APIキー不要）
    uv run python -m app.mcp_server --http          # Streamable HTTP で起動する（http://127.0.0.1:8000/mcp）

引数なしで実行すると stdio（標準入出力）で待ち受ける。これは MCP クライアント（app.mcp_agent など）が
サブプロセスとして起動する使い方なので、手で実行すると入力待ちのまま止まって見える。

第3回では tools.py の関数を agent.py に直接登録した。MCP サーバーにすると、同じ関数を
エージェントのプログラム（app/mcp_agent.py）からも、MCP に対応したほかのソフトウェアからも、
共通の手順で使えるようになる。
"""

import argparse
import json
import random

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from app import tools

# サーバーの名前と説明。クライアントに表示される（設定ファイル側のキー "glossary" とは別物）
server = MCPServer(
    "aie2026-glossary",
    instructions="AIE2026（AIエンジニアリング実践講座）の用語集と各回の要点を提供する。",
)

# 第3回と同じ関数を、そのまま MCP のツールとして公開する。docstring と型ヒントが説明文になる
server.tool()(tools.search_glossary)

# TODO(宿題・基礎): get_lecture_summary も公開しよう

# ---------------------------------------------------------------- 宿題（実装）: make_quiz
LAST_LECTURE = 13  # この講座は全13回

# 引数が範囲外のときの伝え方。比べるときだけ書き換える（既定は "return"）
#   "return"     : メッセージを普通の結果として返す → [tool return] に出る
#   "value_error": ValueError を raise する → [tool error] に出るが、MCP サーバーが中身を隠し
#                  「Error executing tool make_quiz」だけがモデルに届く
#   "tool_error" : MCP の ToolError を raise する → [tool error] に、メッセージもモデルに届く
ERROR_MODE = "return"


def _out_of_range(message: str) -> str:
    if ERROR_MODE == "value_error":
        raise ValueError(message)
    if ERROR_MODE == "tool_error":
        raise ToolError(message)
    return message


@server.tool()
def make_quiz(lecture: int) -> str:
    """指定した回（1〜13 の整数）の用語から、確認問題を 1 問作って返す。

    「第2回の確認問題を出して」「第3回のクイズを作って」のように、
    回を指定して確認問題を求められたときに使う。
    返り値は question（問題）と answer（答え）を持つ JSON。answer は、
    利用者が答えたあとか、答えを求められたときだけ示す。
    """
    if not 1 <= lecture <= LAST_LECTURE:
        return _out_of_range(
            f"第{lecture}回はありません。この講座は第1回〜第{LAST_LECTURE}回です。"
            f"1〜{LAST_LECTURE} の回を指定してください。"
        )
    glossary = tools.load_glossary()
    terms = [t for t in glossary if t["lecture"] == lecture]
    if not terms:
        available = sorted({t["lecture"] for t in glossary})
        return _out_of_range(
            f"第{lecture}回の用語は、まだ用語集にありません。"
            f"確認問題を作れる回: {', '.join(f'第{n}回' for n in available)}"
        )
    term = random.choice(terms)
    return json.dumps(
        {"lecture": lecture, "question": f"「{term['term']}」の意味は？", "answer": term["definition"]},
        ensure_ascii=False,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="用語集 MCP サーバー")
    parser.add_argument("--http", action="store_true", help="Streamable HTTP で起動する（既定は stdio）")
    args = parser.parse_args()
    if args.http:
        print("MCP サーバーを http://127.0.0.1:8000/mcp で起動します（Ctrl+C で停止）")
        server.run(transport="streamable-http")
    else:
        # stdio では標準出力がプロトコルの通信路になるので、print してはいけない
        server.run()


if __name__ == "__main__":
    main()
