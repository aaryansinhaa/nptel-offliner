import os
import tempfile
import shutil
import unittest
import libzim
from scraper.zim_generator import ZimGenerator

class TestZimGenerator(unittest.TestCase):
    def setUp(self):
        self.src_dir = tempfile.mkdtemp()
        self.output_dir = tempfile.mkdtemp()
        self.zim_path = os.path.join(self.output_dir, "test.zim")
        
        # Write some mock files in src_dir
        os.makedirs(os.path.join(self.src_dir, "assets"), exist_ok=True)
        
        with open(os.path.join(self.src_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write("<html>Home Page</html>")
            
        with open(os.path.join(self.src_dir, "db.json"), "w", encoding="utf-8") as f:
            f.write('{"title": "Test Course"}')
            
        with open(os.path.join(self.src_dir, "assets", "logo.png"), "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR...")

    def tearDown(self):
        shutil.rmtree(self.src_dir)
        shutil.rmtree(self.output_dir)

    def test_zim_generation_and_reading(self):
        generator = ZimGenerator()
        generator.create_zim(
            src_dir=self.src_dir,
            output_zim_path=self.zim_path,
            title="Test Offline Course",
            description="Test Description",
            creator_name="Test Prof"
        )
        
        # Verify ZIM file exists
        self.assertTrue(os.path.exists(self.zim_path))
        
        # Verify ZIM contents using libzim.Archive reader
        archive = libzim.Archive(self.zim_path)
        
        # Check metadata
        self.assertEqual(archive.get_metadata("Title").decode("utf-8"), "Test Offline Course")
        self.assertEqual(archive.get_metadata("Description").decode("utf-8"), "Test Description")
        self.assertEqual(archive.get_metadata("Creator").decode("utf-8"), "Test Prof")
        self.assertEqual(archive.get_metadata("Publisher").decode("utf-8"), "openZIM")
        
        # Check main entry path
        self.assertTrue(archive.has_main_entry)
        main_entry = archive.main_entry
        self.assertTrue(main_entry.is_redirect)
        self.assertEqual(main_entry.get_redirect_entry().path, "C/index.html")
        
        # Check index.html content
        self.assertTrue(archive.has_entry_by_path("C/index.html"))
        index_entry = archive.get_entry_by_path("C/index.html")
        index_item = index_entry.get_item()
        self.assertEqual(index_item.mimetype, "text/html")
        # In python-libzim, item.content can be read by accessing it directly
        content = bytes(index_item.content).decode("utf-8")
        self.assertEqual(content, "<html>Home Page</html>")
        
        # Check db.json content
        self.assertTrue(archive.has_entry_by_path("C/db.json"))
        db_entry = archive.get_entry_by_path("C/db.json")
        db_item = db_entry.get_item()
        self.assertEqual(db_item.mimetype, "application/json")
        db_content = bytes(db_item.content).decode("utf-8")
        self.assertEqual(db_content, '{"title": "Test Course"}')
        
        # Check logo.png
        self.assertTrue(archive.has_entry_by_path("C/assets/logo.png"))
        logo_entry = archive.get_entry_by_path("C/assets/logo.png")
        logo_item = logo_entry.get_item()
        self.assertEqual(logo_item.mimetype, "image/png")

if __name__ == "__main__":
    unittest.main()
