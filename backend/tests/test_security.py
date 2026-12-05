import unittest

from fastapi import HTTPException

from services.security import SlidingWindowRateLimiter


class RateLimiterTests(unittest.TestCase):
    def test_limit_rejects_one_request_over_the_window_capacity(self):
        limiter = SlidingWindowRateLimiter()
        limiter.check("client", limit=2, window_seconds=60)
        limiter.check("client", limit=2, window_seconds=60)

        with self.assertRaises(HTTPException) as context:
            limiter.check("client", limit=2, window_seconds=60)

        self.assertEqual(context.exception.status_code, 429)
