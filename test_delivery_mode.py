"""No network or real sending: validate the new automatic delivery gate."""
import unittest
from unittest.mock import Mock,patch
from app import MainWindow,SETTINGS

class AutoDeliveryTests(unittest.TestCase):
    def host(self):
        h=Mock()
        h._auto_delivery_paths={'new.mp4','pending.mp4','sent.mp4'}
        h.export_worker=None
        h.busy.return_value=False
        h.tg_token.text.return_value='token'
        h.tg_chats.text.return_value='123'
        h.export_rows=[{'path':p,'delivery_state':s} for p,s in [('new.mp4','ready'),('pending.mp4','pending'),('sent.mp4','sent'),('old.mp4','ready')]]
        return h
    def test_only_new_ready_items_in_opt_in_mode(self):
        h=self.host()
        with patch.dict(SETTINGS,{'delivery_mode':'auto'}),patch('app.load_telegram',return_value={'token':'token','chats':'123'}),patch('app.validate_token',side_effect=lambda x:x),patch('app.chat_ids',return_value=['123']):
            MainWindow.auto_deliver_finished_batch(h)
        h.dispatch_delivery.assert_called_once_with([{'path':'new.mp4','delivery_state':'ready'}],'token',['123'])
        self.assertEqual(h._auto_delivery_paths,set())
    def test_review_never_sends(self):
        h=self.host()
        with patch.dict(SETTINGS,{'delivery_mode':'review'}):
            MainWindow.auto_deliver_finished_batch(h)
        h.dispatch_delivery.assert_not_called()
    def test_unsaved_connection_never_sends(self):
        h=self.host();h.tg_token.text.return_value='other'
        with patch.dict(SETTINGS,{'delivery_mode':'auto'}),patch('app.load_telegram',return_value={'token':'token','chats':'123'}),patch('app.validate_token',side_effect=lambda x:x),patch('app.chat_ids',return_value=['123']):
            MainWindow.auto_deliver_finished_batch(h)
        h.dispatch_delivery.assert_not_called()
if __name__=='__main__':unittest.main()
