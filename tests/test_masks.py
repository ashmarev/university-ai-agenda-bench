import unittest

from uab.masks import load_definition, match_details, match_names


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
        # «нейронные связи» — не ИИ-новость; ловим только «нейронные сети».
        names = match_names(
            "Ученые проверили нейронные связи", "Текст новости.", definition=self.definition
        )
        self.assertNotIn("нейронные сети", names)

    def test_generative_does_not_match_neurodegenerative(self):
        names = match_names(
            "Эксперт рассказала о саркопении",
            "Обсуждали нейродегенеративный процесс.",
            definition=self.definition,
        )
        self.assertNotIn("генеративный", names)

    def test_stylised_ii_word(self):
        names = match_names(
            "ИИллюзИИ: как появляются выдуманные ссылки",
            "Текст новости.",
            definition=self.definition,
        )
        self.assertIn("ИИ-слово", names)

    def test_chatbot_is_adjacent_not_core(self):
        details = match_details(
            "Официальный чат-бот для учителей",
            "Текст новости.",
            section="core",
            definition=self.definition,
        )
        self.assertEqual(details, [])
        adjacent = match_names(
            "Официальный чат-бот для учителей",
            "Текст новости.",
            section="adjacent",
            definition=self.definition,
        )
        self.assertIn("чат-бот", adjacent)

    def test_artificial_is_in_mask(self):
        names = match_names(
            "Artificial intelligence in education",
            "Текст новости.",
            definition=self.definition,
        )
        self.assertIn("artificial", names)


if __name__ == "__main__":
    unittest.main()
