from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
STUDIO_HTML = ROOT / "site" / "studio" / "index.html"
STUDIO_MIGRATION = ROOT / "supabase" / "migrations" / "20261201010000_studio_individual_accounts_and_assets.sql"
STUDIO_PLAN = ROOT / "docs" / "PRIVATE_STUDIO_BUILD_PLAN.md"
DEPLOY_WORKFLOW = ROOT / ".github" / "workflows" / "deploy.yml"
PREVIEW_WORKFLOW = ROOT / ".github" / "workflows" / "studio-preview.yml"


class PrivateStudioFoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = STUDIO_HTML.read_text(encoding="utf-8")
        cls.migration = STUDIO_MIGRATION.read_text(encoding="utf-8")
        cls.plan = STUDIO_PLAN.read_text(encoding="utf-8")
        cls.deploy_workflow = DEPLOY_WORKFLOW.read_text(encoding="utf-8")
        cls.preview_workflow = PREVIEW_WORKFLOW.read_text(encoding="utf-8")

    def test_studio_has_individual_login_without_prefilled_shared_identity(self):
        self.assertIn('id="email"', self.html)
        self.assertIn('placeholder="Your invited Studio email address"', self.html)
        self.assertNotIn('value="littlecreativemindsllc@gmail.com"', self.html)
        self.assertIn("individual Studio account", self.html)

    def test_studio_checks_membership_before_showing_workspace(self):
        self.assertIn(".from('studio_admins')", self.html)
        self.assertIn(".eq('user_id', session.user.id)", self.html)
        self.assertIn("!membership.is_active", self.html)

    def test_upload_ui_is_private_and_restricts_file_types(self):
        self.assertIn('id="studio-file"', self.html)
        self.assertIn("image/jpeg,image/png,image/webp,image/gif,application/pdf", self.html)
        self.assertIn("file.size > 10 * 1024 * 1024", self.html)
        self.assertIn(".from('studio-assets').upload(path, file", self.html)
        self.assertIn("createSignedUrl('shared/' + file.name, 300)", self.html)
        self.assertIn("It has not been added to the public website.", self.html)

    def test_migration_keeps_bucket_private_and_limits_file_types(self):
        self.assertIn("'studio-assets',", self.migration)
        self.assertIn("false,", self.migration)
        self.assertIn("10485760", self.migration)
        self.assertIn("'application/pdf'", self.migration)
        self.assertNotIn("image/svg+xml", self.migration)

    def test_only_master_admin_can_add_or_manage_editor_memberships(self):
        self.assertIn("public.is_studio_master_admin()", self.migration)
        self.assertIn("role = 'editor'", self.migration)
        self.assertIn("user_id <> (select auth.uid())", self.migration)

    def test_storage_access_requires_active_studio_membership(self):
        self.assertIn("public.is_studio_admin()", self.migration)
        self.assertIn("bucket_id = 'studio-assets'", self.migration)
        self.assertIn("on storage.objects for select", self.migration)
        self.assertIn("on storage.objects for insert", self.migration)


    def test_public_deployment_excludes_private_studio_directory(self):
        self.assertIn("rsync -a --exclude='/studio/' site/ \".production-site/\"", self.deploy_workflow)
        self.assertIn('local_path: "./.production-site/*"', self.deploy_workflow)
        self.assertNotIn('local_path: "./site/*"', self.deploy_workflow)
        self.assertIn('    - "!site/studio/**"', self.deploy_workflow)


    def test_preview_upload_is_manual_branch_only_and_host_verified(self):
        self.assertIn("workflow_dispatch:", self.preview_workflow)
        self.assertIn('default: true', self.preview_workflow)
        self.assertIn('refs/heads/main', self.preview_workflow)
        self.assertIn('StrictHostKeyChecking=yes', self.preview_workflow)
        self.assertIn('SFTP_KNOWN_HOSTS', self.preview_workflow)
        self.assertIn('studio-preview', self.preview_workflow)
        self.assertIn('put *', self.preview_workflow)
        self.assertNotIn('delete_remote_files: true', self.preview_workflow)

    def test_plan_requires_separate_owner_and_sister_identities(self):
        self.assertIn("separate Supabase Auth identity", self.plan)
        self.assertIn("Do not share the owner's login or password.", self.plan)
        self.assertIn("rollback", self.plan.lower())


if __name__ == "__main__":
    unittest.main()
