"""第5回 宿題（実装）: 検索結果に前後ページを付ける処理のテスト（APIキー不要）。"""

import json

from app import retrieval, tools
from app.retrieval import add_neighbors, load_pages


def _hit(page):
    return {**page, "distance": 0.1}


def test_neighbors_are_previous_and_next_page_of_same_document():
    pages = load_pages()
    doc = [p for p in pages if p["document_id"] == "lec02-main"]
    middle = doc[5]
    [result] = add_neighbors([_hit(middle)], window=1, pages=pages)
    assert [n["page_id"] for n in result["neighbors"]] == [doc[4]["page_id"], doc[6]["page_id"]]
    assert [n["relation"] for n in result["neighbors"]] == ["前のページ", "次のページ"]
    assert all({"page", "title", "section", "content"} <= n.keys() for n in result["neighbors"])


def test_first_page_has_no_previous_and_documents_are_not_crossed():
    pages = load_pages()
    first_of_lec02 = next(p for p in pages if p["document_id"] == "lec02-main")
    [result] = add_neighbors([_hit(first_of_lec02)], window=1, pages=pages)
    assert [n["relation"] for n in result["neighbors"]] == ["次のページ"]
    assert all(not n["page_id"].startswith("lec01") for n in result["neighbors"])


def test_pages_are_not_duplicated():
    pages = load_pages()
    doc = [p for p in pages if p["document_id"] == "lec01-main"]
    # 隣り合う 2 ページが両方とも検索結果に入った場合
    results = add_neighbors([_hit(doc[3]), _hit(doc[4])], window=1, pages=pages)
    ids = [r["page_id"] for r in results] + [n["page_id"] for r in results for n in r["neighbors"]]
    assert len(ids) == len(set(ids))
    assert [n["page_id"] for n in results[0]["neighbors"]] == [doc[2]["page_id"]]
    assert [n["page_id"] for n in results[1]["neighbors"]] == [doc[5]["page_id"]]


def test_window_zero_keeps_normal_search_result(monkeypatch):
    pages = load_pages()
    monkeypatch.setattr(retrieval, "search", lambda q: [_hit(pages[0])])
    monkeypatch.setattr(retrieval, "RAG_NEIGHBORS", 0)
    monkeypatch.setattr(retrieval.search_with_neighbors, "__defaults__", (0,))
    result = json.loads(tools.search_materials("LoRA"))["results"][0]
    assert "neighbors" not in result


def test_search_materials_includes_neighbors_when_enabled(monkeypatch):
    pages = load_pages()
    monkeypatch.setattr(retrieval, "search", lambda q: [_hit(pages[3])])
    monkeypatch.setattr(retrieval.search_with_neighbors, "__defaults__", (1,))
    result = json.loads(tools.search_materials("LoRA"))["results"][0]
    assert len(result["neighbors"]) == 2
