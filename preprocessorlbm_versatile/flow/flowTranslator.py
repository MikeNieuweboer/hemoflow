"""Flow speed file creation.

Transforms the fourier parameters from the ANSYS Fluent file into discretized
flow speeds.
"""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


class FourierFlow:
    order = 8  # Order of fourier series

    def __init__(self, name: str, param_dict: dict[str, np.float64]):
        self._name = name
        self._a = np.array([param_dict["a" + str(i)] for i in range(self.order + 1)])
        self._b = np.array([param_dict["b" + str(i)] for i in range(1, self.order + 1)])
        self._w = param_dict["w"]

    def Q(self, flow_time: np.float64) -> np.float64:
        sines = np.sin(
            self._w * flow_time * np.arange(1, self.order + 1), dtype=np.float64
        )
        cosines = np.cos(self._w * flow_time * np.arange(0, self.order + 1))
        return np.sum(self._a * cosines) + np.sum(self._b * sines)

    @property
    def name(self) -> str:
        return self._name


def read_json(path: Path) -> list[FourierFlow]:
    flows = []
    with path.open("r") as f:
        params: dict = json.load(f)
        for name, param_dict in params.items():
            flows.append(FourierFlow(name, param_dict))
    return flows


def parse_args():
    args = argparse.ArgumentParser()
    args.add_argument(
        "input_path",
        help="Path to JSON containing the fourier parameters for each flow.",
    )
    args.add_argument(
        "output_path",
        help="Path to JSON containing the fourier parameters for each flow.",
    )
    args.add_argument(
        "--delta",
        help="Timestep for each row",
        required=True,
        type=np.float64,
    )
    args.add_argument(
        "--time",
        help="Total time to write",
        required=True,
        type=np.float64,
    )
    return args.parse_args()


def write_flow(
    flow: FourierFlow,
    time: np.float64,
    delta: np.float64,
    dir_path: Path,
) -> None:
    data_path = dir_path / (flow.name + ".txt")
    image_path = dir_path / (flow.name + ".png")
    with data_path.open("w") as f:
        t_array = np.arange(0, time + delta, delta, dtype=np.float64)
        f.write(str(len(t_array)) + "\n")
        q_array = np.array(list(map(flow.Q, t_array)))
        for t, q in zip(t_array, q_array, strict=True):
            f.write(f"{t} {q}\n")
        f.write(f"{t_array[0]} {q_array[0]}\n")  # Better matches code in hemoflow.
        plt.ylim((-0.5e-5, 3.6e-5))
        plt.plot(t_array, q_array)
        plt.savefig(image_path)
        plt.cla()


def main():
    args = parse_args()
    input_path = Path(args.input_path)
    flows = read_json(input_path)
    output_path = Path(args.output_path)
    for flow in flows:
        write_flow(flow, args.time, args.delta, output_path)


if __name__ == "__main__":
    main()
