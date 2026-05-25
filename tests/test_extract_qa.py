from routers.interview import _extract_qa_pairs


def test_empty():
    assert _extract_qa_pairs([]) == []


def test_only_assistant_messages():
    history = [{"role": "assistant", "content": "What motivates you?"}]
    assert _extract_qa_pairs(history) == []


def test_single_pair():
    history = [
        {"role": "assistant", "content": "What motivates you?"},
        {"role": "user", "content": "I love challenges."},
    ]
    assert _extract_qa_pairs(history) == [
        {"question": "What motivates you?", "answer": "I love challenges."}
    ]


def test_multiple_pairs():
    history = [
        {"role": "assistant", "content": "Q1"},
        {"role": "user", "content": "A1"},
        {"role": "assistant", "content": "Q2"},
        {"role": "user", "content": "A2"},
    ]
    result = _extract_qa_pairs(history)
    assert result == [
        {"question": "Q1", "answer": "A1"},
        {"question": "Q2", "answer": "A2"},
    ]


def test_leading_user_message_is_ignored():
    history = [
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Q1"},
        {"role": "user", "content": "A1"},
    ]
    assert _extract_qa_pairs(history) == [{"question": "Q1", "answer": "A1"}]


def test_consecutive_assistant_messages_uses_last():
    history = [
        {"role": "assistant", "content": "Q1"},
        {"role": "assistant", "content": "Q2"},
        {"role": "user", "content": "A2"},
    ]
    assert _extract_qa_pairs(history) == [{"question": "Q2", "answer": "A2"}]
