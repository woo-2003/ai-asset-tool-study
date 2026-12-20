"""기사 줄 정리 규칙. 문장은 모두 가상으로 만든 것이다."""
import inspect
import unittest

from text_clean import (
    build_free_text,
    build_postings,
    load_dictionaries,
    make_article_kiwi,
    split_article_lines,
    tokenize,
)


class ArticleLineTests(unittest.TestCase):
    def test_bracket_byline_keeps_the_following_sentence(self):
        kept, removed = split_article_lines(
            "[테스트일보 홍길동 기자] 가상 회사가 새 도구를 발표했다."
        )
        self.assertEqual(kept, "가상 회사가 새 도구를 발표했다.")
        self.assertEqual(removed, [])

    def test_bracket_byline_without_a_body_is_dropped(self):
        kept, removed = split_article_lines("[테스트일보(서울)=홍길동 기자]")
        self.assertEqual(kept, "")
        self.assertEqual(len(removed), 1)

    def test_boilerplate_lines_are_dropped(self):
        lines = [
            "관련기사",
            "- Copyright ⓒ 테스트일보 -",
            "/홍길동 기자([email protected])",
            "This news was translated by AI.",
            "Plain English sentence only.",
            "무단전재 금지",
            "구독 안내",
            "AI Summary",
        ]
        kept, removed = split_article_lines("\n".join(lines))
        self.assertEqual(kept, "")
        self.assertEqual(len(removed), len(lines))

    def test_korean_sentence_with_a_short_latin_word_stays(self):
        kept, removed = split_article_lines("가상 회사는 AI 도구를 도입했다.")
        self.assertEqual(kept, "가상 회사는 AI 도구를 도입했다.")
        self.assertEqual(removed, [])

    def test_long_line_with_subscribe_word_stays(self):
        line = "가상 독자는 구독을 신청한 뒤에도 다른 소식을 계속 읽고 의견을 남겼다고 한다"
        self.assertGreater(len(line), 40)
        kept, removed = split_article_lines(line)
        self.assertEqual(kept, line)
        self.assertEqual(removed, [])

    def test_postings_and_free_text_do_not_use_article_line_rules(self):
        for func in (build_postings, build_free_text, load_dictionaries):
            source = inspect.getsource(func)
            self.assertNotIn("split_article_lines", source)
            self.assertNotIn("is_removed_article_line", source)
            self.assertNotIn("article_stopwords", source)
            self.assertNotIn("make_article_kiwi", source)

    def test_article_kiwi_keeps_the_compound_as_one_noun(self):
        _synonyms, _compounds, user_words, stops = load_dictionaries()
        kiwi = make_article_kiwi(user_words)
        tokens, _english, _count = tokenize("가상 회사는 인공지능 도구를 발표했다.", kiwi, stops)
        words = tokens.split()
        self.assertIn("인공지능", words)
        self.assertNotIn("인공", words)
        self.assertNotIn("지능", words)


if __name__ == "__main__":
    unittest.main()
