#!/usr/bin/env python3
"""Plymouth/GDM handoff patch and post-login boot verification checks (#152)."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
TUNA_DESKTOP = ROOT / "elements/tuna/tuna-desktop.bst"
PATCHES = ROOT / "patches/tuna-desktop"
SYSTEM_PROOF = ROOT / "scripts/system-proof.sh"
JUSTFILE = ROOT / "Justfile"


class PlymouthGdmHandoffTests(unittest.TestCase):
    def test_tuna_desktop_carries_the_patch_queue(self) -> None:
        element = TUNA_DESKTOP.read_text()
        self.assertIn("- kind: patch_queue\n  path: patches/tuna-desktop\n", element)

    def test_every_patch_has_upstream_status_and_numbering(self) -> None:
        patches = sorted(PATCHES.glob("*.patch"))
        self.assertTrue(patches)
        for number, patch in enumerate(patches, 1):
            self.assertTrue(patch.name.startswith(f"{number:04d}-"), patch.name)
            self.assertRegex(
                patch.read_text(),
                r"\nUpstream-Status: (Submitted|Pending|Inappropriate|Accepted|Backport)",
                patch.name,
            )

    def test_gdm_session_registers_early_with_retries(self) -> None:
        text = "".join(p.read_text() for p in sorted(PATCHES.glob("*.patch")))
        self.assertIn("GDM_REGISTER_SESSION", text)
        self.assertIn("GDM_REGISTER_DISPLAY", text)
        self.assertIn("register_gdm_step", text)
        # RegisterSession must be called before wait_for_name(..., SHELL_NAME).
        session_call = text.index("register_gdm_step(alive, run, sleep, GDM_REGISTER_SESSION")
        shell_wait = text.index("wait_for_name(alive, run, sleep, SHELL_NAME)")
        self.assertLess(session_call, shell_wait)

    def test_system_proof_checks_targets_plymouth_and_power_profiles(self) -> None:
        proof = SYSTEM_PROOF.read_text()
        for expected in (
            "multi-user.target",
            "graphical.target",
            "plymouth-quit-wait.service",
            "systemctl is-system-running",
            "org.freedesktop.UPower.PowerProfiles",
        ):
            self.assertIn(expected, proof)

    def test_justfile_boot_test_and_validate_cover_handoff(self) -> None:
        justfile = JUSTFILE.read_text()
        for expected in (
            "multi-user.target:systemctl is-active multi-user.target",
            "graphical.target:systemctl is-active graphical.target",
            "no-plymouth-wait",
            "plymouth-quit-wait.service",
            "not-starting",
            "is-system-running",
            "power-profiles:",
            "org.freedesktop.UPower.PowerProfiles",
            "scripts.test_plymouth_gdm_handoff",
        ):
            self.assertIn(expected, justfile)


if __name__ == "__main__":
    unittest.main()
