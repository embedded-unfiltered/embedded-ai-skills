# Skill catalog

45 standalone skills cover the 48 requested names. Each linked entry contains its own selection guidance and operating procedure.

## Core embedded engineering

| Requested | Implemented | Rationale for consolidation |
| --- | --- | --- |
| `embedded-architecture` | [embedded-architecture](../skills/embedded-architecture/SKILL.md) |  |
| `embedded-c-cpp` | [embedded-c-cpp](../skills/embedded-c-cpp/SKILL.md) |  |
| `embedded-review` | [embedded-review](../skills/embedded-review/SKILL.md) |  |
| `datasheet-analysis` | [datasheet-analysis](../skills/datasheet-analysis/SKILL.md) |  |
| `hardware-analysis` | [hardware-analysis](../skills/hardware-analysis/SKILL.md) |  |
| `firmware-development` | [firmware-development](../skills/firmware-development/SKILL.md) |  |
| `driver-development` | [driver-development](../skills/driver-development/SKILL.md) |  |
| `firmware-refactoring` | [firmware-refactoring](../skills/firmware-refactoring/SKILL.md) |  |

## Debugging and optimization

| Requested | Implemented | Rationale for consolidation |
| --- | --- | --- |
| `embedded-debugging` | [embedded-debugging](../skills/embedded-debugging/SKILL.md) |  |
| `rtos-debugging` | [rtos-debugging](../skills/rtos-debugging/SKILL.md) |  |
| `cortex-m-fault-analysis` | [cortex-m-fault-analysis](../skills/cortex-m-fault-analysis/SKILL.md) |  |
| `memory-optimization` | [memory-optimization](../skills/memory-optimization/SKILL.md) |  |
| `firmware-performance` | [firmware-performance](../skills/firmware-performance/SKILL.md) |  |
| `power-optimization` | [power-optimization](../skills/power-optimization/SKILL.md) |  |
| `hardware-software-debugging` | [embedded-debugging](../skills/embedded-debugging/SKILL.md) | Both start by correlating firmware events with signals, reset state and board evidence. One entry point owns this evidence path. |
| `production-failure-analysis` | [production-failure-analysis](../skills/production-failure-analysis/SKILL.md) |  |

## Platform engineering

| Requested | Implemented | Rationale for consolidation |
| --- | --- | --- |
| `stm32-development` | [stm32-development](../skills/stm32-development/SKILL.md) |  |
| `esp32-development` | [esp32-development](../skills/esp32-development/SKILL.md) |  |
| `freertos-development` | [freertos-development](../skills/freertos-development/SKILL.md) |  |
| `embedded-linux-development` | [embedded-linux-development](../skills/embedded-linux-development/SKILL.md) |  |
| `yocto-development` | [yocto-development](../skills/yocto-development/SKILL.md) |  |
| `quectel-development` | [quectel-development](../skills/quectel-development/SKILL.md) |  |
| `gnss-development` | [gnss-development](../skills/gnss-development/SKILL.md) |  |

## Communication and connectivity

| Requested | Implemented | Rationale for consolidation |
| --- | --- | --- |
| `communication-protocols` | [communication-protocols](../skills/communication-protocols/SKILL.md) |  |
| `iot-networking` | [iot-networking](../skills/iot-networking/SKILL.md) |  |
| `cellular-connectivity` | [cellular-connectivity](../skills/cellular-connectivity/SKILL.md) |  |
| `bluetooth-development` | [bluetooth-development](../skills/bluetooth-development/SKILL.md) |  |
| `network-debugging` | [network-debugging](../skills/network-debugging/SKILL.md) |  |
| `embedded-multimedia` | [embedded-multimedia](../skills/embedded-multimedia/SKILL.md) |  |

## Reliability, security and storage

| Requested | Implemented | Rationale for consolidation |
| --- | --- | --- |
| `embedded-security` | [embedded-security](../skills/embedded-security/SKILL.md) |  |
| `bootloader-ota` | [bootloader-ota](../skills/bootloader-ota/SKILL.md) |  |
| `embedded-storage` | [embedded-storage](../skills/embedded-storage/SKILL.md) |  |
| `firmware-reliability` | [firmware-reliability](../skills/firmware-reliability/SKILL.md) |  |
| `watchdog-recovery` | [firmware-reliability](../skills/firmware-reliability/SKILL.md) | Watchdog supervision and recovery share the progress, reset-loop and safe-state contract. |
| `firmware-logging` | [firmware-logging](../skills/firmware-logging/SKILL.md) |  |
| `firmware-testing` | [firmware-testing](../skills/firmware-testing/SKILL.md) |  |
| `hardware-validation` | [hardware-validation](../skills/hardware-validation/SKILL.md) |  |

## Build and development infrastructure

| Requested | Implemented | Rationale for consolidation |
| --- | --- | --- |
| `build-system-engineering` | [build-system-engineering](../skills/build-system-engineering/SKILL.md) |  |
| `cross-compilation` | [cross-compilation](../skills/cross-compilation/SKILL.md) |  |
| `ci-cd-engineering` | [ci-cd-engineering](../skills/ci-cd-engineering/SKILL.md) |  |
| `firmware-release-management` | [firmware-release-management](../skills/firmware-release-management/SKILL.md) |  |
| `python-engineering` | [python-engineering](../skills/python-engineering/SKILL.md) |  |
| `engineering-calculators` | [engineering-calculators](../skills/engineering-calculators/SKILL.md) |  |

## Documentation and engineering management

| Requested | Implemented | Rationale for consolidation |
| --- | --- | --- |
| `technical-documentation` | [technical-documentation](../skills/technical-documentation/SKILL.md) |  |
| `requirements-engineering` | [requirements-engineering](../skills/requirements-engineering/SKILL.md) |  |
| `system-design-review` | [system-design-review](../skills/system-design-review/SKILL.md) |  |
| `critical-thinking` | [system-design-review](../skills/system-design-review/SKILL.md) | Assumption testing and counterexamples are part of the same evidence-based design review. |
| `engineering-risk-analysis` | [engineering-risk-analysis](../skills/engineering-risk-analysis/SKILL.md) |  |

## Profile membership

- **core** includes `embedded-architecture`, `embedded-c-cpp`, `datasheet-analysis`, `embedded-debugging`, `embedded-review`, `firmware-development`, `firmware-testing`, `hardware-validation`, `requirements-engineering`.
- **mcu** adds `stm32-development`, `esp32-development`, `freertos-development`, `driver-development`, `rtos-debugging`, `cortex-m-fault-analysis`, `hardware-analysis`, `communication-protocols`, `memory-optimization`, `firmware-performance`, `power-optimization`, `engineering-calculators`.
- **linux** adds `embedded-linux-development`, `yocto-development`, `cross-compilation`, `build-system-engineering`, `network-debugging`, `embedded-multimedia`, `ci-cd-engineering`, `firmware-performance`, `memory-optimization`.
- **iot** adds `quectel-development`, `cellular-connectivity`, `gnss-development`, `communication-protocols`, `iot-networking`, `bluetooth-development`, `network-debugging`, `embedded-security`, `bootloader-ota`, `embedded-storage`, `firmware-reliability`, `firmware-logging`, `power-optimization`, `engineering-calculators`, `firmware-performance`.
- **complete** includes every entry in the catalog.
