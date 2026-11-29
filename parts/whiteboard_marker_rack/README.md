# WM01 – 斜め差し込み式マーカーラック

Issue #101。Amazonベーシック12本セット向けの暫定形状。DUPLOとは独立。

- 3列×4段、手前から奥へ15°下がる四角い独立スロット。入口は広げ、奥は閉じる。外周R0.8、表面に版刻印。
- マーカー全長130、最大径20、露出50、直径方向クリアランス2 mm。いずれも未実測。最大径はキャップ・クリップ込みの包絡直径を使用。
- 背面をベッドに置く（STLのZ=0）。印刷Zは設置時のボードからの突出方向、印刷Yは設置時の上方向。穴軸は印刷Zから15°。サポート不要を目標とするが未スライス。
- 背面は平坦。磁石の種類・サイズ・耐荷重が未確定なので、磁石ポケットや固定具は今回未実装。子ども向けに小型磁石を露出させない固定機構と満載時の滑落・剥離・破損試験を別途実施する。**V1は形状試作のみ。ボードへ取り付けて子どもに使わせない。**
- CAD上の円筒掃引・閉じた底・過大径の負例・単一ソリッドを検査。実際の摩擦、握りやすさ、保持力、印刷は未検証。

## 生成

```sh
python -m parts.whiteboard_marker_rack.design --out build/wm01
python -m unittest parts.whiteboard_marker_rack.test -v
# 実測値が届いたら、別の試作出力を作る（数値は例）
python -m parts.whiteboard_marker_rack.design --out build/wm01-trial --marker-length 125 --marker-diameter 18 --angle 15 --cols 4 --rows 3
```

通常生成は WM01-V1.stl / STEP と report.json。CLIの値を変えた生成は WM01-TRIAL として区別し、採用時にはデフォルトと PART_ID、cad-build.json の version / stl を同時に更新する。試作同士も条件ごとに別ディレクトリへ保存する。
