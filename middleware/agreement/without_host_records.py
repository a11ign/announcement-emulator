"""For the tests that run the loop's scripts over the committed rounds: the rounds' host records are not where these run, in CI or under a made-up HOME (A11-961), so every reader, the scripts run from a test
included, takes the committed records. A test module takes it on by importing `setUpModule` and `tearDownModule` from here."""
import os
from unittest import mock

import round2_records

COMMITTED = mock.patch.dict(os.environ, {round2_records.COMMITTED_ONLY: '1'})


def setUpModule(): COMMITTED.start()


def tearDownModule(): COMMITTED.stop()
