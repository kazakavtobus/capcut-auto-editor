import hashlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import updater

class DownloadTests(unittest.TestCase):
    def test_stable_release_and_no_downgrade(self):
        import json
        tag='v11.0.1'
        prefix='https://github.com/'+updater.REPOSITORY+'/releases/download/'+tag+'/'
        release={'tag_name':tag,'prerelease':False,'draft':False,'assets':[
            {'name':name,'browser_download_url':prefix+name} for name in (updater.INSTALLER_NAME,updater.CHECKSUM_NAME)]}
        with patch.object(updater,'CHANNEL','stable'),patch.object(updater,'VERSION','11.0.0'),patch.object(updater,'_download',return_value=json.dumps(release).encode()):
            self.assertEqual(updater.check_release()['tag'],tag)
        with patch.object(updater,'CHANNEL','stable'),patch.object(updater,'VERSION','11.0.1'),patch.object(updater,'_download',return_value=json.dumps(release).encode()):
            self.assertIsNone(updater.check_release())
    def test_verified_cache_and_progress(self):
        payload=b'installer bytes'
        expected=hashlib.sha256(payload).hexdigest().encode()
        release={'tag':'v99.1.0','installer':'https://example.test/installer','checksum':'https://example.test/checksum','size':len(payload)}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'LOCALAPPDATA':tmp}), patch.object(updater,'_download',return_value=expected):
            response=io.BytesIO(payload)
            response.headers={}
            seen=[]
            with patch.object(updater,'urlopen',return_value=response) as download:
                path=updater.download_installer(release,lambda n,t:seen.append((n,t)))
                self.assertEqual(path.read_bytes(),payload)
                self.assertEqual(seen[-1],(len(payload),len(payload)))
                self.assertEqual(updater.download_installer(release),path)
                self.assertEqual(download.call_count,1)
    def test_wrong_digest_does_not_leave_installer(self):
        release={'tag':'v99.1.0','installer':'https://example.test/installer','checksum':'https://example.test/checksum','size':3}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{'LOCALAPPDATA':tmp}), patch.object(updater,'_download',return_value=b'0'*64):
            response=io.BytesIO(b'bad');response.headers={}
            with patch.object(updater,'urlopen',return_value=response):
                with self.assertRaises(updater.UpdateError):updater.download_installer(release)
                self.assertFalse(list(Path(tmp).rglob('*.exe')))
                self.assertFalse(list(Path(tmp).rglob('*.download')))

if __name__=='__main__':unittest.main()
