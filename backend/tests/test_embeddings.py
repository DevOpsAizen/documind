from unittest.mock import Mock

import pytest

from app.errors import AppError
from app.services.embedding_service import EmbeddingService


def test_batches_distinct_texts_and_reuses_the_encoder():
    model = Mock()
    model.encode.side_effect = [[[1, 0], [0, 1]], [[1, 0]]]
    load = Mock(return_value=model)
    service = EmbeddingService(load)

    assert service.encode([]) == []
    assert service.status == "idle"
    assert service.encode(["one", "two", "one"]) == [[1, 0], [0, 1], [1, 0]]
    assert service.encode(["one"]) == [[1, 0]]
    assert service.status == "ready"
    load.assert_called_once()
    assert model.encode.call_args_list[0].args == (["one", "two"],)
    assert model.encode.call_args_list[0].kwargs["normalize_embeddings"] is True


@pytest.mark.parametrize("vectors", [[], [[float("nan")]], [[]]])
def test_a_bad_encoder_result_is_a_retryable_error(vectors):
    model = Mock()
    model.encode.side_effect = [vectors, [[0.2, 0.8]]]
    service = EmbeddingService(lambda: model)

    with pytest.raises(AppError) as error:
        service.encode(["one"])
    assert error.value.status == 503
    assert service.status == "unavailable"
    assert service.encode(["one"]) == [[0.2, 0.8]]
