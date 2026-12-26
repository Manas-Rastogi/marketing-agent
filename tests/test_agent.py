from app.agent.graph import agent


def test_agent_response():

    result = agent.invoke({
        "message": "What is Google Ads?"
    })

    assert result["response"] is not None
    assert len(result["response"]) > 0