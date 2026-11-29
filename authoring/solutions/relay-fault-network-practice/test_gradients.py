import unittest

import numpy as np

from network import backward, forward, loss


class GradientRegression(unittest.TestCase):
    def test_hidden_derivative_tracks_numerical_slope(self):
        x = np.array([[1., -2.], [-1., 1.]])
        y = np.array([0., 1.])
        params = {"w1": np.array([[.4, -.9], [.7, .4]]), "b1": np.array([.1, -.15]),
                  "w2": np.array([.8, -.2]), "b2": np.array(.3)}
        epsilon = 1e-5
        gradient = backward(x, y, params, forward(x, params))["w1"][0, 0]
        upper = params["w1"].copy()
        lower = params["w1"].copy()
        upper[0, 0] += epsilon
        lower[0, 0] -= epsilon
        plus = loss(forward(x, {**params, "w1": upper})[0], y)
        minus = loss(forward(x, {**params, "w1": lower})[0], y)
        self.assertAlmostEqual(gradient, (plus - minus) / (2 * epsilon), places=7)
