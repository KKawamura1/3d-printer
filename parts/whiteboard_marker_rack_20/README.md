# WM02 – 20本用 斜め差し込み式マーカーラック

Issue #101 の WM01 の20本版。スロット・窓・M6磁石タブの形状は WM01-V4 と同一で、列数だけを3→5に変更（5列×4段）。4列×5段は上下の磁石タブ込みで A1 mini の造形範囲を超えるため不可。

- 外形 約121.7 × 163.7 × 82.5 mm（印刷時 X×Y×Z）、中実換算 約220 g（PLA 1.24 g/cm³、スライス後の使用量とは異なる）。
- 磁石は WM01 と同じ Mikankawa φ43・M6 を上下中央に2個、間隔約134 mm。
- WM01-V4 の初回使用記録（12本）は、この幅広・20本満載の構成を検証しない。満載時の滑り・剥がれ、露出ナットの保護は未検証。`physical_fit_validated=false`。

```sh
python -m parts.whiteboard_marker_rack_20.design --out build/wm02
python -m unittest parts.whiteboard_marker_rack_20.test -v
```
