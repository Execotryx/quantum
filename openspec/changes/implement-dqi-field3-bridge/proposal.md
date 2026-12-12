# Implement the pinned DQI field-3 bridge

## Why

The field-3 audit established a phase-safe local Q894 representation on Tony Li and Areeb Ali's Q900 source decoder. It did not serialize the bridge inside the full decoder. A source-bound implementation can verify the physical placements and measure the complete effect with the official DQI verifier.

## What Changes

- Emit the packed field-3 window and splice it into the complete decoder with explicit entry and exit layouts.
- Verify the original register endpoints and phase, and measure the bridge with an outcome-aligned control.
- Run full-strength DQI verification on the emitted bytes and record performance admission separately from correctness.

## Impact

Adds a gated research build tool and source-bound evidence. Whole-circuit qualification still depends on the declared width and complete measured prices.
