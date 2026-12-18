import io
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from assessment import assess
from backend.workflow import transition, distance, metrics


class Rules(unittest.TestCase):
    def test_forward_workflow(self):
        for old,new in zip(["Submitted","Under review","Assigned","In progress"],["Under review","Assigned","In progress","Resolved"]):
            self.assertIsNone(transition(old,new,1,2,"Road repaired"))

    def test_assignment_validation(self):
        self.assertTrue(transition("Under review","Assigned",1,None,""))
        self.assertTrue(transition("Submitted","Resolved",1,2,"Closed"))

    def test_reopen_and_close_require_reasons(self):
        self.assertTrue(transition("In progress","Resolved",1,2,""))
        self.assertTrue(transition("Resolved","Under review",1,2,""))
        self.assertIsNone(transition("Resolved","Under review",1,2,"Damage returned"))

    def test_distance(self):
        point=dict(lat=21.19,lon=81.34)
        self.assertLess(distance(point,dict(lat=21.1905,lon=81.34)),150)
        self.assertGreater(distance(point,dict(lat=21.20,lon=81.34)),150)

    def test_model_invalid_response(self):
        with patch.dict(os.environ,{"AI_PROVIDER":"ollama"}), patch("urllib.request.urlopen",return_value=io.BytesIO(b'{"done":true,"message":{"content":"{}"}}')):
            self.assertEqual(assess(b"img","Waste","Local inconvenience","").source,"Impact rule · AI unavailable")

    def test_metrics(self):
        start=datetime.now(timezone.utc)
        rows=[dict(created=start,resolved_at=start+timedelta(hours=h),priority="Normal",department=None,status="Resolved",category="Waste") for h in (2,6)]
        self.assertEqual(metrics(rows,[])["median_hours"],4)
        self.assertIsNone(metrics([],[])["median_hours"])
        self.assertEqual(metrics(rows,[])["open"],0)

    @patch.dict(os.environ,{"AI_PROVIDER":"ollama"})
    def test_model_receives_note_and_photo(self):
        def response(req,timeout):
            payload=json.loads(req.data)
            self.assertIn("only entrance",payload["messages"][1]["content"])
            self.assertTrue(payload["messages"][1]["images"])
            result=dict(description="A pothole is visible.",priority="High",reason="The citizen reports the only entrance is blocked.")
            return io.BytesIO(json.dumps(dict(done=True,message=dict(content=json.dumps(result)))).encode())
        with patch("urllib.request.urlopen",response):
            review=assess(b"photo","Road damage","Local inconvenience","only entrance")
            self.assertEqual((review.source,review.priority),("Local AI recommendation","High"))

    @patch.dict(os.environ,{"AI_PROVIDER":"ollama"})
    def test_model_failure(self):
        with patch("urllib.request.urlopen",side_effect=TimeoutError):
            review=assess(b"photo","Road damage","Access blocked","")
            self.assertTrue(review.source.startswith("Impact rule"))
            self.assertEqual(review.priority,"High")

    def test_public_draft_selects_only_supplied_actions(self):
        from backend.assistance import draft_from_actions
        with patch("backend.assistance.local_assist",return_value='{"include":[2,1,2,3]}'):
            self.assertEqual(draft_from_actions("crew arrived; lamp tested; call 9999999999"),
                             "Lamp tested. Crew arrived.")
        with patch("backend.assistance.local_assist",return_value='{"include":[20]}'):
            self.assertTrue(draft_from_actions("crew arrived").startswith("AI unavailable"))

    def test_visual_descriptor_distance(self):
        from array import array
        from backend.visual import distance
        first=array('f',[1,0]).tobytes()
        other=array('f',[0,1]).tobytes()
        self.assertEqual(distance(first,first),0)
        self.assertEqual(distance(first,other),1)

    def test_blank_photo_uses_reported_impact(self):
        from PIL import Image
        photo=io.BytesIO()
        Image.new("RGB",(50,50),"grey").save(photo,"JPEG")
        with patch("urllib.request.urlopen") as model:
            review=assess(photo.getvalue(),"Road damage","Access blocked","")
            self.assertEqual(review.priority,"High")
            self.assertIn("Image unclear",review.source)
            self.assertTrue(review.question)
            model.assert_not_called()
