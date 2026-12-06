from datetime import date

from django.conf import settings
from django.test import TestCase

from core.views import _record
from football.models import Game, Season
from team.models import Team


class PostseasonTest(TestCase):

    def setUp(self):
        self.season = Season.objects.create(year=settings.CURRENT_SEASON)
        self.byu = Team.objects.create(name='BYU', logo='https://example.com/byu.png')
        self.ttu = Team.objects.create(name='Texas Tech', logo='https://example.com/ttu.png')
        self.regular = Game.objects.create(
            season=self.season, date=date(2026, 11, 7), opponent=self.byu,
            points_for=28, points_against=20, is_conference_game=True,
        )
        # Left marked as a conference game on purpose: it still must not count.
        self.title_game = Game.objects.create(
            season=self.season, date=date(2026, 12, 4), opponent=self.ttu,
            points_for=34, points_against=33, is_conference_game=True,
            is_postseason=True, is_neutral_site=True, is_home_game=False,
            postseason_title='Big 12 Championship Game',
            postseason_logo='uteshub/images/postseason/big12.png',
            venue='AT&T Stadium, Arlington, TX',
        )
        self.playoff = Game.objects.create(
            season=self.season, date=date(2026, 12, 31), opponent=None,
            is_postseason=True, is_neutral_site=True,
            postseason_title='College Football Playoff',
            postseason_logo='https://example.com/cfp.png',
        )

    def test_postseason_left_out_of_conference_record(self):
        record = _record([self.regular, self.title_game, self.playoff])
        self.assertEqual(record['overall'], '2-0')
        self.assertEqual(record['conference'], '1-0')

    def test_site(self):
        self.assertEqual(self.regular.site, 'home')
        self.assertEqual(self.title_game.site, 'neutral')

    def test_logo_url(self):
        self.assertTrue(self.title_game.postseason_logo_url.endswith('uteshub/images/postseason/big12.png'))
        self.assertEqual(self.playoff.postseason_logo_url, 'https://example.com/cfp.png')
        self.assertIsNone(self.regular.postseason_logo_url)

    def test_won_title(self):
        self.assertTrue(self.title_game.won_title)
        self.assertFalse(self.regular.won_title)
        self.assertFalse(self.playoff.won_title)

    def test_str_without_opponent(self):
        self.assertIn('TBA', str(self.playoff))

    def test_homepage_shows_postseason_section(self):
        response = self.client.get('/', HTTP_HOST='localhost')
        html = response.content.decode()
        self.assertEqual(response.status_code, 200)
        self.assertIn('Regular season', html)
        self.assertIn('Postseason', html)
        self.assertIn('Big 12 Championship Game', html)
        self.assertIn('AT&amp;T Stadium, Arlington, TX', html)
        self.assertIn('Neutral', html)
        self.assertIn('Champions', html)
        self.assertIn('Opponent TBA', html)
        self.assertIn('https://example.com/cfp.png', html)
        # The regular-season game stays in the plain list, not a postseason box.
        self.assertEqual(html.count('class="uh-post"'), 2)

    def test_homepage_without_postseason_looks_as_before(self):
        Game.objects.filter(is_postseason=True).delete()
        html = self.client.get('/', HTTP_HOST='localhost').content.decode()
        self.assertNotIn('Regular season', html)
        self.assertNotIn('uh-post-divider', html)
