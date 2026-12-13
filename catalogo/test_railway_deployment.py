from pathlib import Path
from tempfile import TemporaryDirectory

from django.http import Http404
from django.test import RequestFactory, SimpleTestCase, override_settings

from railway_start import SEED_MARKER, initialize_persistent_data
from tienda_juegos.media_views import serve_public_media


class PublicMediaServingTests(SimpleTestCase):
    def test_public_image_is_served_from_media_root(self):
        with TemporaryDirectory() as temporary_directory:
            media_root = Path(temporary_directory)
            image_path = media_root / "juegos" / "sample.png"
            image_path.parent.mkdir()
            image_path.write_bytes(b"png content")

            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.get("/media/juegos/sample.png")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response["Content-Type"], "image/png")
            self.assertEqual(b"".join(response.streaming_content), b"png content")
            response.close()

    def test_media_route_rejects_traversal_and_non_images(self):
        with TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            media_root = root / "media"
            media_root.mkdir()
            (root / "outside.png").write_bytes(b"outside")
            (media_root / "private.txt").write_text("private", encoding="utf-8")

            with override_settings(MEDIA_ROOT=media_root):
                traversal_response = self.client.get("/media/../outside.png")
                text_response = self.client.get("/media/private.txt")

            self.assertEqual(traversal_response.status_code, 404)
            self.assertEqual(text_response.status_code, 404)

    def test_media_view_rejects_unsafe_path_directly(self):
        request = RequestFactory().get("/media/../secret.png")

        with TemporaryDirectory() as temporary_directory:
            with override_settings(MEDIA_ROOT=temporary_directory):
                with self.assertRaises(Http404):
                    serve_public_media(request, "../secret.png")


class RailwayPersistentDataTests(SimpleTestCase):
    def make_source(self, root):
        project_root = Path(root) / "project"
        project_root.mkdir()
        (project_root / "db.sqlite3").write_bytes(b"seed database")
        image_path = project_root / "media" / "juegos" / "cover.png"
        image_path.parent.mkdir(parents=True)
        image_path.write_bytes(b"seed image")
        return project_root, image_path

    def test_seed_copies_initial_data_without_overwriting_volume(self):
        with TemporaryDirectory() as temporary_directory:
            project_root, source_image = self.make_source(temporary_directory)
            data_dir = Path(temporary_directory) / "volume"
            data_dir.mkdir()

            initialize_persistent_data(project_root, data_dir)

            database_path = data_dir / "db.sqlite3"
            image_path = data_dir / "media" / "juegos" / "cover.png"
            self.assertEqual(database_path.read_bytes(), b"seed database")
            self.assertEqual(image_path.read_bytes(), b"seed image")
            self.assertTrue((data_dir / SEED_MARKER).is_file())

            database_path.write_bytes(b"live database")
            image_path.write_bytes(b"live image")
            source_image.write_bytes(b"changed repository image")
            initialize_persistent_data(project_root, data_dir)

            self.assertEqual(database_path.read_bytes(), b"live database")
            self.assertEqual(image_path.read_bytes(), b"live image")

    def test_initialized_volume_with_missing_database_fails_closed(self):
        with TemporaryDirectory() as temporary_directory:
            project_root, _ = self.make_source(temporary_directory)
            data_dir = Path(temporary_directory) / "volume"
            data_dir.mkdir()
            initialize_persistent_data(project_root, data_dir)
            (data_dir / "db.sqlite3").unlink()

            with self.assertRaisesRegex(RuntimeError, "no se copiará"):
                initialize_persistent_data(project_root, data_dir)

    def test_data_volume_must_be_outside_project_checkout(self):
        with TemporaryDirectory() as temporary_directory:
            project_root, _ = self.make_source(temporary_directory)
            data_dir = project_root / "volume"
            data_dir.mkdir()

            with self.assertRaisesRegex(RuntimeError, "fuera del directorio"):
                initialize_persistent_data(project_root, data_dir)
