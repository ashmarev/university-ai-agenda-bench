import unittest

from benchmark.uab.rules import is_ai_relevant


class RulesTest(unittest.TestCase):
    def test_title_hit_is_positive(self):
        relevant, found = is_ai_relevant(
            "В вузе обсудили искусственный интеллект", "Текст новости."
        )
        self.assertTrue(relevant)
        self.assertIn("искусственный интеллект", found)

    def test_false_friend_is_not_positive(self):
        relevant, _ = is_ai_relevant(
            "Искусственное давление на рынке", "Экономическая новость."
        )
        self.assertFalse(relevant)

    def test_digital_news_is_not_positive(self):
        relevant, _ = is_ai_relevant(
            "Открыт цифровой приём документов",
            "Электронные сервисы и цифровая трансформация университета.",
        )
        self.assertFalse(relevant)

    def test_english_artificial_token(self):
        relevant, found = is_ai_relevant(
            "Artificial general intelligence: a university view", "Текст новости."
        )
        self.assertTrue(relevant)
        self.assertIn("artificial", found)

    def test_neuromorphic_and_gigachat(self):
        relevant, found = is_ai_relevant(
            "Ученые обсудили нейроморфные системы", "Текст новости."
        )
        self.assertTrue(relevant)
        self.assertIn("нейроморфн", found)
        relevant, found = is_ai_relevant(
            "Чувашский язык внедряют в «Гигачат»", "Текст новости."
        )
        self.assertTrue(relevant)
        self.assertIn("гигачат", found)

    def test_lead_and_three_terms(self):
        relevant, found = is_ai_relevant(
            "Новости недели",
            "Нейросети и ИИ обсуждали на конференции. "
            "Также говорили про машинное обучение и датасеты.",
        )
        self.assertTrue(relevant)
        self.assertGreaterEqual(len(found), 3)


if __name__ == "__main__":
    unittest.main()
