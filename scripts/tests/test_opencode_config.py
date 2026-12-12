"""OpenCode package ownership tests in disposable homes, never real provisioning.

The opencode group merges only dotfiles-owned CLI presentation keys into
cli.json and must never create a global opencode.json(c); dotagents owns that
file's behavioral keys through its own reviewed placement route. The
checkout-local workspace scaffold is separate and stays inside the checkout.

Run with python3 -m unittest discover -s scripts/tests -v.
"""

import json
import shutil
import unittest

from mise_test_support import MISE, REPO, MiseFixture

GIT = shutil.which("git")

NEW_BLOCK = (
    '[dotfiles."~/.config/opencode/cli.json/dotfiles"]\n'
    'source = "../../packages/opencode/.config/opencode/cli.json"\n'
    'merge = true\n'
)
OLD_BLOCK = (
    '[dotfile_groups.opencode.entries]\n'
    '"~/.config/opencode/cli.json" = { mode = "template" }\n'
)
NEW_EXCLUDE = 'exclude = ["*.example", "cli.json", "opencode.jsonc", "opencode.json"]'
OLD_EXCLUDE = 'exclude = ["*.example"]'


@unittest.skipUnless(MISE and GIT, "mise and git are required")
class OpencodePackageTests(MiseFixture):
    def setUp(self):
        super().setUp()
        # Model an approving user: mise refuses existing-file overwrites in
        # non-TTY runs without this, matching interactive make link approval.
        self.env["MISE_YES"] = "1"
        # Fixture-local package tree with its own Git index for manifest = "git".
        self.package = self.checkout / "packages/opencode/.config/opencode"
        self.package.mkdir(parents=True)
        source = REPO / "packages/opencode/.config/opencode"
        for name in ("cli.json", "opencode.jsonc.example"):
            shutil.copyfile(source / name, self.package / name)
        for name in ("config.toml", "miserc.toml", "global/tools.toml",
                     "global/platform.toml", "conf.d/workspace.toml.example",
                     "workspace/opencode.jsonc.example"):
            destination = self.config / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REPO / ".config/mise" / name, destination)
        self.write(self.config / "config.local.toml",
                   '[bootstrap]\ndotfile_groups = ["opencode"]\n')
        self.run_command([GIT, "init", "-q"], cwd=self.checkout)
        self.run_command([GIT, "add", "packages"], cwd=self.checkout)
        self.cli = self.home / ".config/opencode/cli.json"
        self.global_jsonc = self.home / ".config/opencode/opencode.jsonc"
        self.global_json = self.home / ".config/opencode/opencode.json"

    def apply(self, *arguments):
        result = self.run_command([MISE, "dotfiles", "apply", *arguments],
                                  cwd=self.checkout)
        self.assert_success(result)
        return result

    def write_config(self, text):
        (self.config / "config.toml").write_text(text)

    def repo_config(self):
        return (REPO / ".config/mise/config.toml").read_text()

    def test_merge_creates_cli_json_without_global_opencode_config(self):
        self.apply()
        config = json.loads(self.cli.read_text())
        self.assertEqual(config["$schema"], "https://opencode.ai/v2/cli.json")
        self.assertEqual(config["theme"]["name"], "system")
        self.assertFalse(self.global_jsonc.exists())
        self.assertFalse(self.global_json.exists())
        # The workspace scaffold stays checkout-local, never global.
        self.assertTrue((self.checkout / "opencode.jsonc").is_file())

    def test_merge_preserves_unrelated_cli_settings(self):
        self.cli.parent.mkdir(parents=True)
        self.cli.write_text(json.dumps({
            "$schema": "https://opencode.ai/v2/cli.json",
            "theme": {"name": "nord", "mode": "dark"},
            "animations": False,
            "cursor": {"style": "block", "blinking": True},
        }))
        self.apply()
        config = json.loads(self.cli.read_text())
        self.assertEqual(config["theme"]["name"], "system")
        self.assertEqual(config["theme"]["mode"], "dark")
        self.assertIs(config["animations"], False)
        self.assertEqual(config["cursor"], {"style": "block", "blinking": True})
        self.assertFalse(self.cli.is_symlink())
        self.assertFalse(self.global_jsonc.exists())

    def test_reapply_is_idempotent(self):
        self.apply()
        first = (self.cli.read_bytes(), self.cli.stat().st_mtime_ns)
        self.apply()
        self.assertEqual((self.cli.read_bytes(), self.cli.stat().st_mtime_ns), first)

    def test_tracked_opencode_configs_are_never_deployed(self):
        (self.package / "opencode.jsonc").write_text('{"instructions": []}\n')
        (self.package / "opencode.json").write_text('{"instructions": []}\n')
        self.run_command([GIT, "add", "packages"], cwd=self.checkout)
        self.apply()
        self.assertFalse(self.global_jsonc.exists())
        self.assertFalse(self.global_json.exists())
        self.assertFalse((self.home / ".config/opencode/opencode.jsonc.example").exists())
        self.assertTrue(self.cli.is_file())

    def test_template_to_merge_transition_keeps_file_and_settings(self):
        old = self.repo_config().replace(NEW_BLOCK, "").replace(NEW_EXCLUDE, OLD_EXCLUDE)
        self.write_config(old + "\n" + OLD_BLOCK)
        self.apply()
        # A terminal-client or manual edit after the old whole-file deployment.
        config = json.loads(self.cli.read_text())
        config["theme"]["name"] = "nord"
        config["animations"] = False
        self.cli.write_text(json.dumps(config))
        self.write_config(self.repo_config())
        self.apply()
        merged = json.loads(self.cli.read_text())
        self.assertEqual(merged["theme"]["name"], "system")
        self.assertIs(merged["animations"], False)
        self.assertFalse(self.cli.is_symlink())
        # An explicit prune must not treat the merged file as orphaned.
        before = self.cli.read_bytes()
        self.apply("--prune", "--yes")
        self.assertTrue(self.cli.is_file())
        self.assertEqual(self.cli.read_bytes(), before)
        self.assertFalse(self.global_jsonc.exists())


if __name__ == "__main__":
    unittest.main()
