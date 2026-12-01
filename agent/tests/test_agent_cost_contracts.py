import json
from agent.llm_agent.agent import AswennaAgent
from agent.llm_agent.llm_client import LLMResponse
from agent.llm_agent.logger import TurnLogger
from agent.llm_agent.template_engine import render_benchmark, render_cost_estimate


def test_missing_cost_total_is_not_rendered_as_zero():
    answer = render_cost_estimate({'crop': 'Paddy', 'predicted_cost': {}})
    assert 'Rs Unavailable' in answer
    assert 'Rs 0.00' not in answer


def test_benchmark_template_uses_per_acre_typical_amount():
    answer = render_benchmark({'crop': 'Tomato', 'typical_cost_estimate_lkr': 1200000,
                              'typical_cost_per_acre_lkr': 600000, 'classification': 'inside'})
    assert '600,000.00/acre' in answer
    assert '1,200,000.00/acre' not in answer


def test_hybrid_benchmark_does_not_invent_missing_reported_cost(tmp_path):
    class SlotsClient:
        def chat(self, **kwargs):
            return LLMResponse(content=json.dumps({'intent': 'benchmark_cost', 'crop': 'Tomato',
                'district': 'Badulla', 'season': 'Maha', 'reported_cost': None}))
    agent = AswennaAgent(llm_client=SlotsClient(), logger=TurnLogger(tmp_path / 'turns.jsonl'))
    result = agent.chat('Is my Tomato budget in Badulla Maha normal?', hybrid_slot_extraction=True)
    assert result['tool_calls'] == []
    assert 'reported cost' in result['answer']
