# wrench-patch v0.1.0

Compute feasible planar regions for a static six-axis wrench and report witnesses under the stated contact assumptions. Includes a small offline demonstration.

## Install from a release

Python 3.11 or later. The wheel has no third-party runtime dependencies.

Download `wrench_patch-0.1.0-py3-none-any.whl` and `SHA256SUMS` from the [release page](https://github.com/yuezhihuafou/wrench-patch/releases/tag/v0.1.0). In the download directory, verify the file with `sha256sum --check --ignore-missing SHA256SUMS` on Linux. Install it in a dedicated environment.

```sh
python3 -m pip install --no-deps ./wrench_patch-0.1.0-py3-none-any.whl
```

## Reproduce the example

The tagged source includes the example inputs and tests. Run these commands from a new directory.

```sh
git clone --depth 1 --branch v0.1.0 https://github.com/yuezhihuafou/wrench-patch.git
cd wrench-patch
python3 -m wrenchpatch scan examples/left.json
python3 -m unittest discover -s tests
```

See the [README](https://github.com/yuezhihuafou/wrench-patch/blob/v0.1.0/README.md) for assumptions and limitations. Released under the [MIT license](https://github.com/yuezhihuafou/wrench-patch/blob/v0.1.0/LICENSE).
