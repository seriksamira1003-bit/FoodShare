"""Offline tests for AI wiring; never make a paid API request."""
import os
import sys
import types
import unittest
from unittest.mock import patch

from ai_assistant import ask_foodshare, current_key, save_key, delete_key


class AIAssistantTests(unittest.TestCase):
    def test_os_keyring_storage_does_not_use_sqlite(self):
        vault={}
        fake=types.SimpleNamespace(
            set_password=lambda service,account,value:vault.__setitem__((service,account),value),
            get_password=lambda service,account:vault.get((service,account)),
            delete_password=lambda service,account:vault.pop((service,account),None),
        )
        key="sk-test-"+"a"*30  # Clearly fictional; never a real API key.
        with patch.dict(sys.modules,{"keyring":fake}),patch.dict(os.environ,{"OPENAI_API_KEY":""}):
            save_key(key)
            self.assertEqual(current_key(),key)
            delete_key()
            self.assertEqual(current_key(),"")
            with self.assertRaises(ValueError):save_key("bad-key")

    def test_chat_sends_bounded_history_to_responses_api(self):
        calls=[]
        class FakeResponses:
            def create(self,**kwargs):
                calls.append(kwargs)
                return types.SimpleNamespace(output_text="Сәлем! FoodShare көмектеседі.")
        class FakeOpenAI:
            def __init__(self,**kwargs):
                self.responses=FakeResponses()
                self.api_key=kwargs["api_key"]
        with patch.dict(sys.modules,{"openai":types.SimpleNamespace(OpenAI=FakeOpenAI)}):
            response=ask_foodshare([{"role":"user","content":"FoodShare не үшін керек?"}],"kk","sk-fake")
        self.assertIn("Сәлем!",response)
        self.assertEqual(len(calls),1)
        self.assertFalse(calls[0]["store"])
        self.assertEqual(calls[0]["input"][0]["role"],"user")


if __name__=="__main__":unittest.main()
