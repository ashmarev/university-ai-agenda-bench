import unittest

from benchmark.uab.masks import load_definition, match_names


class MasksTest(unittest.TestCase):
    def setUp(self):
        self.definition = load_definition()

    def test_neural_network_forms(self):
        names = match_names(
            "Нейросети в образовании",
            "Текст про нейросетевые модели.",
            definition=self.definition,
        )
        self.assertIn("нейросети", names)

    def test_bare_neuron_is_not_a_core_match(self):
        names = match_names(
            "Ученые проверили нейронные связи", "Текст новости.", definition=self.definition
        )
        self.assertNotIn("нейронные сети", names)

    def test_generative_model_does_not_match_neurodegenerative(self):
        names = match_names(
            "Эксперт рассказала о саркопении",
            "Обсуждали нейродегенеративный процесс.",
            definition=self.definition,
        )
        self.assertNotIn("генеративная модель", names)
        names = match_names(
            "Новая генеративная модель в вузе", "Текст новости.", definition=self.definition
        )
        self.assertIn("генеративная модель", names)

    def test_stylised_ii_word(self):
        names = match_names(
            "ИИллюзИИ: как появляются выдуманные ссылки",
            "Текст новости.",
            definition=self.definition,
        )
        self.assertIn("ИИ-слово", names)

    def test_new_mask_terms(self):
        cases = [
            ("Сервис умеет распознавать лица", "распознавать лица/речь"),
            ("В вузе внедряют интеллектуальный помощник", "интеллектуальный помощник"),
            ("Обсудили алгоритмическую предвзятость", "алгоритмическая предвзятость"),
            ("Разработка диалоговых систем", "диалоговые системы"),
            ("Методы обработки естественного языка", "обработка языка"),
            ("Автоматическое реферирование новостей", "автоматическая разметка/реферирование"),
            ("Мультиагентная система для вуза", "мультиагент"),
        ]
        for title, expected in cases:
            with self.subTest(title=title):
                names = match_names(title, "", definition=self.definition)
                self.assertIn(expected, names)

    def test_artificial_is_in_mask(self):
        names = match_names(
            "Artificial intelligence in education",
            "Текст новости.",
            definition=self.definition,
        )
        self.assertIn("artificial", names)


if __name__ == "__main__":
    unittest.main()
