"""Test data factories using factory_boy.

Usage:
    from test_data.factories import SearchQueryFactory
    query = SearchQueryFactory()
    batch = SearchQueryFactory.build_batch(3)
"""

import factory


class SearchQueryFactory(factory.Factory):
    """Запросы, по которым точно есть канал: названия крупных каналов.

    Граничные случаи с явным ожидаемым исходом лежат в ``search_queries.json``.
    """

    class Meta:
        model = dict

    query = factory.Iterator(["Матч", "Россия", "Звезда", "Спас", "Культура"])
    expected = "results"
    match = factory.SelfAttribute("query")
    id = factory.LazyAttribute(lambda obj: obj.query.replace(" ", "_"))
    category = "валидный"
    reason = "Название известного канала"
