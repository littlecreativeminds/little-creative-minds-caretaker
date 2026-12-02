from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PHOTO_STUDIO = ROOT / "site" / "studio" / "photo-studio.html"
STUDIO_HOME = ROOT / "site" / "studio" / "index.html"


class StudioPhotoStudioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = PHOTO_STUDIO.read_text(encoding="utf-8")
        cls.home = STUDIO_HOME.read_text(encoding="utf-8")

    def test_photo_studio_has_its_own_dashboard_destination(self):
        self.assertIn('href="/studio-preview/photo-studio.html"', self.home)
        self.assertIn('title>Photo Studio', self.page)
        self.assertIn('href="/studio-preview/#photo-library"', self.page)

    def test_photo_studio_requires_authenticated_active_studio_membership(self):
        self.assertIn("auth.getSession()", self.page)
        self.assertIn(".from('studio_admins')", self.page)
        self.assertIn(".eq('user_id',user.id)", self.page)
        self.assertIn("membership.data?.is_active", self.page)
        self.assertIn("['master_admin','editor']", self.page)
        self.assertNotIn("service_role", self.page.lower())

    def test_only_private_signed_images_are_loaded_for_editing(self):
        self.assertIn("storage.from('studio-assets').list('shared'", self.page)
        self.assertIn("storage.from('studio-assets').createSignedUrls", self.page)
        self.assertIn("createSignedUrls(eligible.map(file=>'shared/'+file.name),300)", self.page)
        self.assertIn("img.crossOrigin='anonymous'", self.page)
        self.assertIn("image/jpeg|png|webp", self.page)
        self.assertIn("Animated GIFs remain untouched", self.page)

    def test_editor_supports_crop_rotate_and_color_adjustments(self):
        for element_id in ("crop-ratio", "zoom", "brightness", "contrast", "saturation",
                           "rotate-left", "rotate-right", "reset-edit", "alt-text", "caption"):
            self.assertIn('id="' + element_id + '"', self.page)
        for ratio in ("original", "square", "landscape", "portrait"):
            self.assertIn('value="' + ratio + '"', self.page)
        self.assertIn("ctx.rotate(rotation*Math.PI/180)", self.page)
        self.assertIn("ctx.filter='brightness('", self.page)
        self.assertIn("drawImage(rotated,sx,sy,cw,ch,0,0,ow,oh)", self.page)

    def test_three_responsive_private_sizes_are_created(self):
        self.assertIn("{size:'large',max:1600,quality:.88}", self.page)
        self.assertIn("{size:'medium',max:960,quality:.84}", self.page)
        self.assertIn("{size:'thumbnail',max:480,quality:.78}", self.page)
        self.assertIn("canvas.toBlob", self.page)
        self.assertIn("contentType:'image/jpeg',upsert:false", self.page)

    def test_original_photo_is_never_overwritten_or_published(self):
        self.assertIn("Your original is never overwritten.", self.page)
        self.assertIn("Original kept unchanged", self.page)
        self.assertIn("published:false", self.page)
        self.assertIn("activation_status:'draft_only'", self.page)
        self.assertIn("upsert:false", self.page)
        self.assertNotIn(".update(", self.page.split("async function saveEdit")[0])
        self.assertNotIn("public: true", self.page)

    def test_private_edit_versions_reference_original_and_derivative_paths(self):
        self.assertIn("kind:'photo_studio_edit'", self.page)
        self.assertIn("project_key:projectKey", self.page)
        self.assertIn("revision_number:revision", self.page)
        self.assertIn("original_path:selectedPath", self.page)
        self.assertIn("derivatives", self.page)
        self.assertIn("from('studio_content_versions').insert", self.page)
        self.assertIn("from('studio_content_versions').update", self.page)
        self.assertIn("eq('created_by',user.id)", self.page)

    def test_page_does_not_use_public_project_or_storage_endpoints(self):
        self.assertNotIn("publicUrl(", self.page)
        self.assertNotIn("createPublicUrl(", self.page)
        self.assertNotIn("innerHTML", self.page)
        self.assertNotIn("fetch(", self.page)


if __name__ == "__main__":
    unittest.main()
