import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import urlencode
spec=importlib.util.spec_from_file_location('desktop_helper',Path(__file__).resolve().parents[1]/'desktop_helper.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
class DesktopContract(unittest.TestCase):
    def test_valid_link(self):
        uri='santtos-redacao://desktop?'+urlencode({'server':'http://192.168.1.10:8790','ticket':'a'*64})
        self.assertEqual(helper.decode_uri(uri),('http://192.168.1.10:8790','a'*64))
    def test_rejects_bad_link(self):
        for server in ['file:///C:/test','http://user:password@host','http://host/another/path','http://host?query=x']:
            with self.assertRaises(ValueError):helper.decode_uri('santtos-redacao://desktop?'+urlencode({'server':server,'ticket':'a'*64}))
    def test_explorer_selects_without_executing_video(self):
        args=helper.explorer_args(r'C:\Vídeos\Matéria & chamada.mp4')
        self.assertTrue(args[0].endswith('explorer.exe'));self.assertEqual(args[1],'/select,');self.assertEqual(args[2],r'C:\Vídeos\Matéria & chamada.mp4')
        self.assertEqual(helper.explorer_args(r'\\SERVIDOR\Videos\a.mp4')[2],r'\\SERVIDOR\Videos\a.mp4')
    def test_rejects_non_file_commands(self):
        for path in ['https://host/file.mp4','relative.mp4','C:\\bad\npath',r'\\.\device',r'C:\test".mp4']:
            with self.assertRaises(ValueError):helper.explorer_args(path)
    def test_material_folder_picker_and_cancellation(self):
        with patch('tkinter.filedialog.askdirectory',return_value='//SERVIDOR/Materiais/Pauta com acentos') as dialog:
            result=helper.select_material_folder(None)
            self.assertEqual(result,{'status':'ok','path':'//SERVIDOR/Materiais/Pauta com acentos'})
            self.assertTrue(dialog.call_args.kwargs['mustexist'])
        with patch('tkinter.filedialog.askdirectory',return_value=''):
            self.assertEqual(helper.select_material_folder(None),{'status':'cancelled'})

if __name__=='__main__':unittest.main(verbosity=2)
