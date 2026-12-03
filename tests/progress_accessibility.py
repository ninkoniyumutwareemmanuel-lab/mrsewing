"""Ensure progress/semantic fixes preserve validators, payloads and visual source."""
from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
BASE='9cb4a07b43322421e05198898977048f64aca749'


def before(name):
    return subprocess.check_output(['git','show',BASE+':'+name],cwd=ROOT,text=True)


class ProgressAccessibilityTests(unittest.TestCase):
    def test_group_semantics_only_in_approved_wrappers(self):
        for name in ['_templates/shared/footer.html','_templates/homepage-footer.html','_templates/contact.html']:
            with self.subTest(name=name):
                old=before(name)
                expected=old.replace('class="social-icons" aria-label="Social media"',
                                     'class="social-icons" role="group" aria-label="Social media"')
                expected=expected.replace('class="contact-hero-actions" aria-label="Quick contact options"',
                                          'class="contact-hero-actions" role="group" aria-label="Quick contact options"')
                if name == '_templates/shared/footer.html':
                    # Latest owner removes the ordinary Terms navigation item;
                    # Privacy/Refund and the effective contractual source stay.
                    term='<li><a href="/terms-and-conditions/">Terms &amp; Conditions</a></li>'
                    self.assertEqual(expected.count(term),1)
                    expected=expected.replace(term,'')
                    self.assertIn('href="/privacy-policy/"',expected)
                    self.assertIn('href="/refund-policy/"',expected)
                self.assertNotEqual(expected,old)
                self.assertEqual((ROOT/name).read_text(),expected)

    def test_dialog_validation_and_analytics_step_contract_unchanged(self):
        name='_templates/tailoring-request-dialog.js'
        old,current=before(name),(ROOT/name).read_text()
        start="  next.addEventListener('click',()=>{"
        end='  // The original validator'
        block=lambda text:text[text.index(start):text.index(end)]
        self.assertEqual(block(current),block(old))
        self.assertIn("support(form,'request_step_completed',quoteStep+1)",current)
        self.assertIn("dialog.setAttribute('aria-describedby',progress.id)",current)
        self.assertNotIn("caption+' · '+(quoteStep+1)+' of '+parts.length",current)

    def test_no_dialog_visual_or_form_schema_changes(self):
        from ia_scope_preservation import assert_information_scope
        assert_information_scope(self)
        for name in ['_templates/tailoring-request-dialog.css','_data/customer-policy-facts.json',
                     'scripts/quotation_commercial.py']:
            path=ROOT/name
            if path.exists():
                with self.subTest(name=name):
                    self.assertEqual(path.read_text(),before(name))


if __name__=='__main__':
    unittest.main()
