---
draft: true
---

# グラフィックス基礎③ Shader②：PBR とセルルック

[シラバス](../index.md) ｜ 章の課題：[3章の課題](../problems/s3/index.md)

## 概要

---

鉄の剣も木の盾も、同じ白っぽい質感に見えてしまう。逆に、アニメ調のキャラクターを置いたら、陰影がリアル寄りになって絵柄と合わない。
ゲームの絵作りでは、「本物らしく見せたい」場合と「イラストのように見せたい」場合で、陰影の付け方を変える必要があります。

この単元では、その2つの方向を扱います。

- **PBR（物理ベースレンダリング）**：Unity の Lit マテリアルが使っている、本物らしく見せる方法。Base Color・Metallic・Smoothness の3つの値で材質を表します。
- **セルルック**：明るさをなめらかに変えず、「明るい／影」の2色に塗り分ける方法。このプロジェクトの DemoGame のトゥーンシェーダーの簡単版を、Shader Graph で自分で作ります。

どちらも出発点は、[補足：光の陰影とベクトル](phong.md)で見た「**N と L を比べる**」です。セルルックの演習では、Directional Light を回すと影の境目が動くところまで作ります。

---

## 演習の準備 { #setup }

---

| 用途 | シーン |
| --- | --- |
| **使用シーン** | `Assets/Application/Section3-Graphics/PBRToon/PBRToon_Work.unity` |
| **完成見本** | `Assets/Application/Section3-Graphics/PBRToon/PBRToon_Sample.unity` |

`PBRToon_Work` には、地面 `Ground`、球 `SpherePBR`・`SphereToon`、`Main Camera`、`Directional Light` だけが置いてあります。マテリアルとシェーダーは授業の中で自分で作ります。

完成見本 `PBRToon_Sample` には、次のものが置いてあります。

| オブジェクト | 内容 | 使う節 |
| --- | --- | --- |
| `PBRSpheres` | Metallic と Smoothness を変えた Lit の球 6 個（`Sphere_M0_S0` 〜 `Sphere_M1_S1`） | [Base Color・Metallic・Smoothness](#pbr-params) |
| `ToonSpheres` | 比べるための Lit の球 `SphereLit`（マテリアルは `Lit_M0_S05`）と、セルルックの球 `SphereToon` | [セルルックを Shader Graph で作る](#toon) |

| 素材 | 場所（`Assets/Application/Section3-Graphics/PBRToon/`） |
| --- | --- |
| `Lit_M0_S0.mat` 〜 `Lit_M1_S1.mat` | `PBRSpheres` の球のマテリアル。名前の `M` が Metallic、`S` が Smoothness（`S05` は 0.5） |
| `SimpleToon.shadergraph` | セルルックの Shader Graph の見本 |
| `SimpleToon.mat` | `SimpleToon` を使ったマテリアル。`SphereToon` に付いている |
| `Ground.mat` | 地面のマテリアル |

![PBRToon_Sample を Game ビューで見たところ](images/pbr-toon-sample.png)

左の6個が `PBRSpheres`（手前の列が Metallic 0、奥の列が Metallic 1。左から Smoothness 0・0.5・1）、右の2個が `ToonSpheres`（左が Lit、右がセルルック）です。

> 見本は**答え**です。まず自分で作ってから、うまくいかないときに開いて見比べてください。

---

## 授業の進め方

---

1. 前回までのふりかえり：陰影は N・L・V・R の向きを内積で比べて決まること、Shader Graph の Fragment に色をつなぐと見た目が変わることを確認する。
2. PBR の考え方を、Phong との違いからイメージでつかむ。
3. `PBRToon_Work` の `SpherePBR` に Lit マテリアルを付け、Base Color・Metallic・Smoothness を動かして、見本の `PBRSpheres` と見比べる。
4. DemoGame のトゥーンシェーダーが何をしているかを分解し、簡単版で残すところを決める。
5. Shader Graph でセルルックの Shader を作り、`SphereToon` に付ける。
6. Directional Light を回して、影の境目が動くことを確かめる。

---

## 前回までのふりかえり

---

[補足：光の陰影とベクトル](phong.md)では、陰影を次の4つの向きで考えました。

| 記号 | 名前 | 何の向きか |
| --- | --- | --- |
| **N** | 法線（Normal） | 面がどちらを向いているか |
| **L** | 光の向き（Light） | 表面から光源へ向かう向き |
| **V** | 視線の向き（View） | 表面からカメラ（目）へ向かう向き |
| **R** | 反射の向き（Reflect） | 光が鏡のように跳ね返っていく向き |

2つの向きの内積は、「どれだけそろっているか」を返します。同じ向きなら 1、直角なら 0、反対向きなら -1 です。
拡散反射光は N と L、鏡面反射光は R と V を比べ、環境光で全体を底上げしていました。

[Shader①](shader.md) では、Shader Graph の **Fragment** にある **Base Color** につないだ値が、画面に出る色になることを見ました。今回はそこに「光の向きで変わる色」をつなぎます。

---

## PBR（物理ベースレンダリング）の基礎

---

PBR（Physically Based Rendering）は、光と材質の関係を、現実の物理に近いルールで計算する方法です。Unity の URP では **Lit** マテリアルが PBR を使っています。

### Phong との違い（イメージ）

---

PBR も、考え方の骨組みは Phong と同じ「**拡散反射＋鏡面反射＋環境からの光**」です。違いは、現実に近づけるための約束がいくつか入っていることです。

| | Phong の反射モデル | PBR |
| --- | --- | --- |
| 光の量 | 拡散と鏡面を足すので、当たった光より明るくなることがある | 跳ね返る光が、当たった光より多くならないようにする |
| ハイライトの大きさ | 大きさと明るさを別々に決める | つるつるなほど小さく明るく、ざらざらなほど大きく暗くなる |
| 環境からの光 | 全体を一定の明るさで底上げするだけ | 周りの景色（空や Reflection Probe）を映り込みとして使う |
| 材質の決め方 | 色やハイライトの強さを、ライトに合わせて手で調整する | Base Color・Metallic・Smoothness で材質を決めれば、ライトを変えてもそれらしく見える |

最後の行が、ゲーム開発では一番うれしい点です。昼のステージでも夜のステージでも、同じマテリアルのまま「鉄は鉄らしく、木は木らしく」見えます。

### Base Color・Metallic・Smoothness { #pbr-params }

---

Lit マテリアルで材質を決める主な値は、次の3つです。

| 値 | 何を決めるか | Phong で言うと |
| --- | --- | --- |
| **Base Color** | 表面そのものの色 | 拡散反射光の色 |
| **Metallic** | 金属か、金属でないか。0 が非金属、1 が金属 | 拡散反射光と鏡面反射光の割合と色 |
| **Smoothness** | 表面のつるつる具合。0 がざらざら、1 がつるつる | ハイライトの大きさ・映り込みのぼけ具合 |

Metallic は「反射の強さ」ではありません。材質の種類を表します。

- **非金属（Metallic 0）**：プラスチック、木、布、肌など。Base Color は拡散反射光の色として出ます。つるつるにしても、映り込みやハイライトは白っぽく、自分の色はつきません。
- **金属（Metallic 1）**：鉄、金、銅など。拡散反射光がほとんどなく、見た目のほとんどが映り込みになります。映り込みに Base Color の色がつきます。

完成見本の `PBRSpheres` で確かめます。どの球も Base Color は同じオレンジです。

1. 手前の列（Metallic 0）を左から見る → Smoothness が上がるほど、ハイライトが小さく鋭くなる。球の色はオレンジのまま
2. 奥の列（Metallic 1）を見る → 全体が暗く、映り込みがオレンジ色になる。Smoothness 1 の球には、空と地面がはっきり映る
3. 同じ Smoothness の手前と奥を比べる → 色が「表面の色」に見えるか、「映り込みの色」に見えるかが違う

金属の球が暗く見えるのは、周りの景色をそのまま映しているからです。このシーンには空と灰色の地面しかないので、映るものも空と地面だけです。

!!! note "画像準備中：Lit マテリアルの Inspector"
    `Lit_M1_S05` の Inspector で、Surface Inputs の Base Map（色）・Metallic・Smoothness の位置が分かる画面を載せます。予定画像：`images/pbr-lit-inspector.png`。

#### やってみる

1. `PBRToon_Work` を開く。
2. Project ウィンドウで右クリック → **Create → Material** でマテリアルを作り、`SpherePBR` にドラッグする（Shader は `Universal Render Pipeline/Lit` のまま）。
3. Base Color を好きな色にする。
4. Metallic と Smoothness を 0 と 1 の間で動かし、見本の `PBRSpheres` と同じ見え方になるか確かめる。
5. 「鉄」「金」「プラスチック」「ゴム」それぞれに見える組み合わせを探す。

### Reflection Probe の役割

---

PBR では、Smoothness が高い面ほど周りの景色がはっきり映ります。その「周りの景色」はどこから来るのでしょうか。

- 何も置いていなければ、空（Skybox）が映る。[Skybox](lighting.md#skybox) で見た Environment Reflections がこれ
- [Reflection Probe](lighting.md#reflection-probe) を置くと、その場所から見た景色を撮影して、範囲内の物に映す

```mermaid
flowchart LR
    S["空（Skybox）"] --> E["映り込みの元になる景色"]
    P["Reflection Probe<br>その場所の景色を撮影"] --> E
    E --> M["Lit マテリアル<br>Smoothness で映り方のぼけを決める<br>Metallic で映り込みの色を決める"]
    M --> C["画面に出る色"]
```

映り込みの元になる景色は、空か Reflection Probe が用意します。マテリアルの Smoothness と Metallic は、その景色を「どれくらいはっきり」「何色で」映すかを決めます。
部屋の中に金属の物を置いたのに外の空が映ってしまうときは、Reflection Probe を置いて、部屋の中の景色を撮影させます。

---

## セルルックを Shader Graph で作る { #toon }

---

セルルックは、アニメや漫画のように、明るい部分と影の部分を**はっきりした境目で塗り分ける**表現です。
Lit マテリアルは明るさをなめらかに変えるので、そのままではセルルックになりません。そこで、陰影の計算を自分の Shader で行います。

### DemoGame のトゥーンシェーダーを分解する

---

このプロジェクトの DemoGame は、プレイヤーも敵もステージも、1本のトゥーンシェーダー `Assets/_DemoGame/Graphics/Shaders/DemoToon.shader` で描いています。HLSL で書かれていて、中心になる計算は次の流れです。

1. N と L の内積を取る
2. その値を、しきい値（Shade Threshold）で「明るい／影」に区切る
3. 明るい側は Base Color、影の側は Shade Color で塗る

DemoToon はこれに加えて、いくつかの工夫をしています。今回の簡単版では、中心の流れだけを作ります。

| DemoToon がしていること | 今回の簡単版 |
| --- | --- |
| N と L の内積で明るさを決める | 作る |
| しきい値で「明るい／影」の2色に塗り分ける | 作る |
| 内積の -1〜1 を 0〜1 に直してから区切る（half Lambert） | 作らない。-1〜1 のまま区切る |
| 影を2段階（1st Shade・2nd Shade）にする | 作らない。影は1色 |
| 境目を少しだけぼかす（Shade Softness） | 作らない。境目はくっきり |
| 他の物体が落とす影を受ける | 作らない |
| 輪郭線・リムライト・ヒット時の点滅など | 作らない |

> 学生は `_DemoGame` のファイルを編集しません。DemoToon は読むだけにして、自分の Shader は `PBRToon_Work` 用に新しく作ります。

### 考え方：N・L をしきい値で区切る

---

```mermaid
flowchart LR
    N["N<br>Normal Vector（World）"] --> D["Dot Product<br>N と L の内積"]
    ML["Main Light Direction<br>光が進む向き"] --> NG["Negate<br>向きを反対にして L にする"]
    NG --> D
    T["Threshold"] --> ST["Step<br>しきい値で 0 か 1 に区切る"]
    D --> ST
    SC["Shade Color"] --> LP["Lerp<br>0 なら影色、1 なら明るい色"]
    BC["Base Color"] --> LP
    ST --> LP
    LP --> F["Fragment の Base Color"]
```

上の段で N と L の内積を求め、真ん中の Step でしきい値より大きいか小さいかを 0 と 1 に区切ります。最後の Lerp で、0 なら Shade Color、1 なら Base Color を選んで、Fragment の Base Color に渡します。

| N と L の関係 | 内積 | Threshold が 0 のとき | 塗る色 |
| --- | --- | --- | --- |
| 面が光の方を向いている | 0 より大きい（〜1） | Step の結果は 1 | Base Color |
| 面が光と直角〜反対を向いている | 0 以下（〜-1） | Step の結果は 0 | Shade Color |

Lit マテリアルでは、内積の値に合わせて明るさが少しずつ変わるので、陰影はなめらかです。セルルックでは、内積の値を Step で 0 か 1 にしてしまうので、境目がくっきりします。
**Threshold** を上げると影の範囲が広がり、下げると狭くなります。

### 光の向きを取る：Main Light Direction ノード

---

Shader Graph では、シーンのメインライト（ふつうは Directional Light）の向きを **Main Light Direction** ノードで取れます。

注意が1つあります。このノードが返すのは、**光が進んでいく向き**（光源から表面へ向かう向き）です。phong.md の L は「表面から光源へ向かう向き」なので、ちょうど反対です。
そのため、**Negate** ノード（符号を反対にする）を通してから Dot Product につなぎます。Negate を忘れると、明るい側と影の側が逆になります。

> Main Light Direction ノードは、Shader Graph の編集ウィンドウのプレビューでは決まった向きの仮の値を使います。本当のライトの向きは、Scene ビューと Game ビューで確かめてください。

### Unlit Shader Graph で作る理由

---

今回は **Unlit Shader Graph** を使います。
Lit Shader Graph を使うと、Unity が PBR の陰影を自動で付けます。自分で塗り分けた色の上に、さらになめらかな陰影が重なってしまい、セルルックになりません。
Unlit は「つないだ色をそのまま出す」ので、陰影は自分で作った分だけになります。

### 手順

---

1. Project ウィンドウで右クリック → **Create → Shader Graph → URP → Unlit Shader Graph** を選び、名前を付ける（例：`MyToon`）。
2. ダブルクリックで編集ウィンドウを開く。
3. Blackboard（左上）の **+** で、次の3つのプロパティを作る。

    | 名前 | 種類 | 初期値 |
    | --- | --- | --- |
    | `Base Color` | Color | 明るい側の色（例：オレンジ） |
    | `Shade Color` | Color | 影の側の色（例：暗い赤紫） |
    | `Threshold` | Float（Mode を Slider、Min -1・Max 1） | 0 |

4. 空いている所を右クリック → **Create Node** で、次のノードを置く。

    | ノード | 設定 |
    | --- | --- |
    | **Normal Vector** | Space を **World** にする |
    | **Main Light Direction** | なし |
    | **Negate** | なし |
    | **Dot Product** | なし |
    | **Step** | なし |
    | **Lerp** | なし |

5. 次のようにつなぐ。
    - Normal Vector の Out → Dot Product の **A**
    - Main Light Direction の Direction → Negate の **In**、Negate の Out → Dot Product の **B**
    - `Threshold` → Step の **Edge**、Dot Product の Out → Step の **In**
    - `Shade Color` → Lerp の **A**、`Base Color` → Lerp の **B**、Step の Out → Lerp の **T**
    - Lerp の Out → Fragment の **Base Color**
6. 左上の **Save Asset** を押す。
7. 作った Shader Graph を右クリック → **Create → Material** でマテリアルを作り、`SphereToon` にドラッグする。

!!! note "画像準備中：セルルックの Shader Graph"
    見本 `SimpleToon.shadergraph` の編集ウィンドウ全体（Blackboard の3つのプロパティ、6つのノード、Fragment の Base Color までのつながりが見える状態）を載せます。予定画像：`images/toon-shader-graph.png`。

Step の Edge と In の役割に注意してください。Step は「In が Edge 以上なら 1、そうでなければ 0」を返します。Edge 側にしきい値、In 側に内積をつなぎます。

### 確かめる：ライトを回すと境目が動く

---

1. Hierarchy で `Directional Light` を選ぶ。
2. Scene ビューで回転ツール（**E** キー）を使い、ライトを回す。または Inspector の Rotation の Y を変える。
3. `SphereToon` の明るい側と影の側の境目が、ライトの向きに合わせて動くことを確かめる。
4. マテリアルの **Threshold** を動かし、影の範囲が広がったり狭まったりすることを確かめる。

![PBRToon_Sample で Directional Light を回したあと](images/toon-light-rotated.png)

この画像は、[演習の準備](#setup)の画像から Directional Light の向きだけを変えたものです。右端の `SphereToon` の影の側が、左から右へ移動しています。隣の Lit の球 `SphereLit` も明るい面が動きますが、明るさはなめらかに変わり、くっきりした境目はできません。

視点（Scene ビューのカメラ）を動かしても、境目は動きません。N と L だけを比べていて、V を使っていないからです。これは phong.md の拡散反射光と同じ性質です。

---

## 🧯 うまくいかないとき

---

| 症状 | 原因と対処 |
| --- | --- |
| 明るい側と影の側が**逆になる** | Main Light Direction を Negate に通していない。または Lerp の A と B が逆 |
| 球が**全部 Base Color**、または**全部 Shade Color** になる | Step の Edge と In が逆。または Threshold が 1 や -1 になっている |
| ライトを回しても**境目が動かない** | 回しているライトがメインライトになっていない。Directional Light が複数あるときは、1つにして確かめる |
| 境目が**なめらかにぼける** | Unlit ではなく Lit Shader Graph で作っている。Unity の陰影が上に重なっている |
| Normal Vector の向きが**おかしい** | Normal Vector の Space が World になっていない。Main Light Direction はワールド空間の向きなので、そろえる |
| Shader Graph を編集したのに**見た目が変わらない** | Save Asset を押していない |
| Metallic を 1 にしたら**真っ暗になった** | 周りに映すものがない。空（Skybox）や Reflection Probe の設定を確認する |

---

## まとめ

---

- **PBR** は、Phong と同じ「拡散反射＋鏡面反射＋環境からの光」を、現実に近いルールで計算する方法。URP の Lit マテリアルが使っている
- **Base Color** は表面の色、**Metallic** は金属かどうか、**Smoothness** はつるつる具合を決める。Metallic は反射の強さではない
- 映り込みの元になる景色は、**空（Skybox）か Reflection Probe** が用意する
- **セルルック**は、N と L の内積を **Step でしきい値に区切り**、Base Color と Shade Color に塗り分ける
- Main Light Direction ノードは光が進む向きを返すので、**Negate で L の向きに直してから**内積を取る
- 陰影を自分で作るときは、**Unlit Shader Graph** を使う

次の [PostProcess](postprocess.md) では、物体1つ1つの色ではなく、描き終わった画面全体を加工する方法を扱います。

---

## 🔗 参考リンク

---

- [Lit Shader（URP）](https://docs.unity3d.com/6000.3/Documentation/Manual/urp/lit-shader.html)
- [Main Light Direction Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Main-Light-Direction-Node.html)
- [Dot Product Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Dot-Product-Node.html)
- [Step Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Step-Node.html)
- [Physically based rendering（Wikipedia）](https://en.wikipedia.org/wiki/Physically_based_rendering)

---

[シラバス](../index.md) ｜ 前の単元：[Shader①](shader.md) ｜ 次の単元：[PostProcess](postprocess.md)
