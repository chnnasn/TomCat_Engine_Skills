import unittest
from tomcat_skills.scenario import run


class Fake:
    def __init__(self, results):
        self.results, self.calls = iter(results), []

    def call(self, name, arguments):
        self.calls.append((name, arguments))
        return next(self.results)


class ScenarioTests(unittest.TestCase):
    def test_invalid_save_name_rejected_before_write(self):
        client = Fake([])
        result = run({'version': 1, 'steps': [
            {'tool': 'entity_create', 'arguments': {'name': 'test'}, 'save_as': 'bad.name'}
        ]}, client)
        self.assertFalse(result['ok'])
        self.assertEqual(client.calls, [])

    def test_ids_keep_precision_through_references(self):
        client = Fake([{'ok':True,'data':{'id':'18446744073709551615'}}, {'ok':True,'data':{}}])
        result = run({'version':1,'steps':[{'tool':'entity_create','arguments':{'name':'test'},'save_as':'actor'},
            {'tool':'entity_get','arguments':{'entity_id':{'$ref':'actor.id'}}}]},client)
        self.assertTrue(result['ok'])
        self.assertEqual(client.calls[1][1]['entity_id'],'18446744073709551615')

    def test_ambiguous_write_stops_without_retry(self):
        client=Fake([{'ok':False,'error':{'code':'OUTCOME_UNKNOWN','request_id':'original'}}])
        result=run({'version':1,'steps':[{'tool':'runtime_step'},{'tool':'runtime_step'}]},client)
        self.assertFalse(result['ok'])
        self.assertEqual(len(client.calls),1)
        self.assertEqual(result['steps'][0]['result']['error']['request_id'],'original')

    def test_writes_cannot_be_polled(self):
        client=Fake([])
        result=run({'version':1,'steps':[{'tool':'runtime_step','wait_until':{'path':'frame','equals':5}}]},client)
        self.assertFalse(result['ok'])
        self.assertEqual(client.calls,[])

    def test_expected_rejection_and_read_poll(self):
        client=Fake([{'ok':False,'error':{'code':'INVALID_ARGUMENT'}},{'ok':True,'data':{'current':False}},{'ok':True,'data':{'current':True}}])
        result=run({'version':1,'steps':[{'tool':'runtime_step','expect_error':'INVALID_ARGUMENT'},
            {'tool':'script_get_status','wait_until':{'path':'current','equals':True}}]},client)
        self.assertTrue(result['ok'])
        self.assertEqual(len(client.calls),3)
