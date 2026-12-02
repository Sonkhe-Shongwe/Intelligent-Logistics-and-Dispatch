# D-172 P0.14 activation preparation | 2 December 2026

Parent 98710ab6c45f6c3a8a51f6d4aba6c799503886e1. [D-171 controller review](P0_14_D171_JOINT_CONTROLLER_REVIEW_2026-12-02.md). Owner approved exact bounded operation D172-P014-JOINT-01; see D-172 in [decision register](../../DECISIONS.md). Strict R0. No activation issued.

## Verified preparation

New [joint_guard.py](../../../proofs/m0/joint_guard.py) provides exclusive local journal directory creation, atomic bounded JSON receipts, sanitised partial sample retention and a full 60-second bracketing gate with real timestamp cadence and positive app/browser process coverage. Linux assistant Python 3.13.5: python -B joint_guard.py, 9/9 PASS, 0.008s, exit 0. Exact tested Git blob 78c824e4cd0a594be5f5e388127211f0fff5fbcf; SHA256 3630e9b01693b6b6516f79a2a84b57d56cebc13e84d0e264cc2d392b61a653a1. Synthetic tests only. Prior controller can lose partial samples on failure and accepts insufficient measured window coverage; integration and one-shot asset/activation binding remain pending. No controller activation, acquisition, build, Windows/browser runtime or new acceptance. Prior operation and consumed local receipts retained unchanged. Direct GitHub clone from assistant Linux failed DNS; connector used. No workflow files at verified parent tree.

Next: integrate the guard and exact source/asset binding, verify offline, publish reviewed activation before issuing owner command. P0.14 NOT_RUN; P0 14/20=70%; P0-C4/5=80%; research19/19; historical packages4/9.
