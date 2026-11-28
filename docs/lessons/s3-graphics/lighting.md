# グラフィックス基礎① Lighting

[シラバス](../index.md) ｜ 章の課題：[3章の課題](../problems/s3/index.md)

## 概要

---

同じモデル、同じ配置でも、光の置き方ひとつで「昼の広場」にも「不気味な地下室」にもなります。
ライティングは飾りではなく、**世界観そのものを決める工程**です。

一方で、光の計算はとても重い処理です。光の数を増やすほど、毎フレームの計算が増えていきます。
この単元では、光の**見た目**と**コスト**の両方を見ていきます。

Unity の Light の種類と、ライトを受ける側（Material・MeshRenderer）の設定を確認し、
**リアルタイムで計算する光**と**事前に焼き付ける（Bake する）光**を使い分けられるようになることが目標です。

## 演習の準備 { #setup }

---

| 用途 | シーン |
| --- | --- |
| **使用シーン** | `Assets/Application/Section3-Graphics/Lighting/Lighting_Work.unity`（何も置いていない空のシーン。課題で使う） |
| **完成見本** | `Assets/Application/Section3-Graphics/Lighting/Lighting_Sample.unity` |

完成見本の `Lighting_Sample` には、テーマごとに GameObject のまとまり（グループ）が置いてあります。**最初はすべて非アクティブ**です。
授業では説明の順にグループを1つずつアクティブにして、実演しながら進めます。見比べたいときは `Lighting_Sample` を開き、同じ順に確認してください。

| グループ | 中身 | 使う節 |
| --- | --- | --- |
| `SampleSpheres` | Directional Light と、設定違いの球4つ | [Directional Light](#directional-light)・[ライトを受ける側の設定](#lit-unlit)・[Cast Shadows](#cast-shadows) |
| `Plane` | 地面（Static） | `PointLight` と一緒にアクティブにする |
| `PointLight` | Point Light 2つ | [Point Light](#point-light)・[ライティングを Bake する](#bake) |
| `SpotLight` | Spot Light と球 | [Spot Light](#spot-light) |
| `AreaLight` | Area Light 2つと球 | [Area Light](#area-light) |
| `Reflection Probe` | Reflection Probe・鏡面の地面・Static あり／なしの Cube | [Reflection Probe](#reflection-probe) |
| `Skybox` | 低い角度の Directional Light・オレンジの球 `SphereLit`・鏡面の球 `SphereMirror` | [Skybox](#skybox) |
| `Fog` | Directional Light と、カメラから 10m〜50m の距離に並べた柱5本（`Pillar_10m`〜`Pillar_50m`） | [Fog](#fog) |

> 1つのグループを見終わったら、非アクティブに戻してから次のグループを開いてください。
> 複数のグループを同時に開くと、光が混ざってどの設定の結果なのか分からなくなります。

## 授業の進め方

---

1. Light の種類と、Lighting まわりの用語を確認する。
2. `SampleSpheres` で、**光を受ける側**の設定（Lit / Unlit、Cast Shadows）による違いを見る。
3. Point・Spot・Area の各ライトを置き、光り方の違いを比べる。
4. `PointLight` のライトを Bake し、ライトを消しても光が残ることを確かめる。
5. `Reflection Probe` で、周りの景色が映り込む床を作る。
6. `Skybox` で、空を差し替えると背景・環境光・反射が変わることを見る。
7. `Fog` で、遠くの物ほど霧の色に近づくことを見る。

---

## 光が届いて、目へ戻るまで

---

物体の色は、Materialの色だけでは決まりません。入ってくる光、面の向き、材質による反射、周囲からの回り込みが重なって決まります。これは現実の撮影や他の3Dソフトでも共通する関係です。

```mermaid
flowchart LR
    L["光源"] -->|"直接光"| O["物体の表面"]
    L --> W["壁や床"]
    W -->|"反射した間接光"| O
    O -->|"材質・法線に応じた反射"| C["カメラ"]
```

光源から直接届く光に加え、壁や床で反射して届く光があります。影の中が完全な黒にならない理由の1つが、この間接光です。リアルタイムとBakeの違いは、こうした計算のどの部分をいつ行うかにあります。

### 陰と影を分けて見る

---

球の面が光と反対を向いて暗くなることと、別の物体が光を遮って地面に影を落とすことは別の原因です。Litの陰影、Cast Shadows、Receive Shadowsを分けて確認すると、何を切り替えた結果かを説明できます。

比較ではカメラと露出を固定し、ライト・Material・影の設定のうち1つだけ変えます。[Light Modes](https://docs.unity3d.com/6000.3/Documentation/Manual/LightModes.html)も参照してください。

> 明るい面・暗い面・ハイライトが、光と面と目の「向き」からどう決まるかは、[補足資料：光の陰影とベクトル（Phong の反射モデル）](phong.md)で図を使って説明しています。

## Light の種類

---

Hierarchy で右クリック → **Light** から作成できます。

| ライト | 光り方 | 現実でいうと |
| --- | --- | --- |
| **Directional Light** | シーン全体に、同じ向きから光を当てる | 太陽 |
| **Point Light** | 1点から全方向に光を広げる | 電球・街灯 |
| **Spot Light** | 1点から円錐の形に光を当てる | 懐中電灯・舞台のスポットライト |
| **Area Light** | 面から光を出す | 天井の蛍光灯パネル・窓から入る光 |
| 2D Light | 2D 用（この単元では扱わない） | — |

### Lighting 関連の用語

---

| 用語 | 意味 |
| --- | --- |
| **Lit / Unlit** | 光の影響を受ける Material かどうか |
| **Shadow** | 影 |
| **Bake** | ライティングの計算を、制作中に一度だけ行って結果を保存しておくこと |
| **Reflection Probe** | 周りの景色の映り込み（反射）を作る仕組み |
| **Light Probe** | 動くオブジェクトにも、Bake した光を当てる仕組み |
| **Skybox** | 何もない方向に描かれる背景の空。環境光・環境反射の入力にもなる |
| **Fog** | カメラから遠い物ほど、霧の色に近づける表現 |

---

## Directional Light

---

**`SampleSpheres` をアクティブにして**、中の `Directional Light` を選んでください。

Directional Light は、シーン上の**すべての GameObject に、同じ向きから光を当てます。** 太陽光のようなものです。
**位置は関係なく、回転（光の向き）だけが結果に影響します。** Rotation を変えて、球の明るい面と影の向きが変わることを確かめてください。

![Directional Light の Rotation Y が -287.466 のとき](images/directional-light-rotation-y-287.png)

![Directional Light の Rotation Y が 0 のとき](images/directional-light-rotation-y0.png)

Rotation の Y だけを変えた2枚です。球の明るい面と、地面に落ちる影の向きが変わります。

ライトには **Mode** の設定があります。

| Mode | 内容 |
| --- | --- |
| **Realtime** | ゲーム中、毎フレームライティングを計算する。ライトや物を動かすと光と影も動く |
| **Baked** | 制作中に一度だけ計算して保存する（[Bake](#bake)）。実行時は保存データを参照する。配置や光を変更したら再Bakeが必要 |
| **Mixed** | 直接光・間接光・影をリアルタイムとBakeで分担する。詳細はMixed Lightingのモードによる |

> Directional Light は**シーン全体を照らす主光源**なので、キャラクターの影を動かすために **Realtime** で使うことが多いです。
> それ以外のライトで、**動かない物を照らすもの**は、基本的に Bake をおすすめします。

---

## ライトを受ける側の設定（Lit / Unlit） { #lit-unlit }

---

`SampleSpheres` の4つの球は、**ライトはまったく同じで、受ける側の設定だけ**が違います。

![4つのSphereの比較](images/sample-spheres-comparison.png)

| 球 | Material | MeshRenderer の Cast Shadows |
| --- | --- | --- |
| `SphereLIt` | `SphereLit`（Lit） | On |
| `SphereLItNotShadow` | `SphereLit`（Lit） | Off |
| `SphereLItShadowOnly` | `SphereLit`（Lit） | Shadows Only |
| `SphereUnLIt` | `SphereUnLit`（Unlit） | On |

**Lit / Unlit** は、その Material が**光の影響を受ける Shader** を使っているかどうかです。
Lit は光の向きに応じて明るい面と暗い面ができ、立体に見えます。Unlit は光を計算しないので、**のっぺりとした円**に見えます。

![Lit マテリアルの設定項目](images/material-lit.png)

![Unlit マテリアルの設定項目](images/material-unlit.png)

2つの Material の Inspector を見比べてください。**Shader が違うと、Material で設定できる項目そのものが変わります。**
Unlit は設定項目が少なく軽い反面、立体感は出ません。UI やエフェクト、あえて陰影を付けない表現に使います。

> Shader が「光をどう計算するか」を決めている、という話は次の単元 [Shader](shader.md) で扱います。

---

## Cast Shadows

---

**MeshRenderer** コンポーネントの **Lighting → Cast Shadows** で、そのオブジェクトが**影を落とすかどうか**を決めます。

![MeshRenderer の Cast Shadows 設定](images/mesh-renderer-cast-shadows.png)

| 設定 | 結果 |
| --- | --- |
| **On** | 影を落とす |
| **Off** | 影を落とさない。地面に影ができない |
| **Shadows Only** | メッシュが消えて、**影だけ**が残る |

Shadows Only は、見た目は別の簡単なモデルで出し、影だけ本物の形で落とす、といった使い方ができます。

---

## Point Light

---

`SampleSpheres` を非アクティブに戻し、**`PointLight` と `Plane`（地面）をアクティブにしてください。**

Point Light は、1点から全方向に光を広げます。現実でいうと、**電球や街灯**です。
**Range**（光が届く距離）と **Intensity**（明るさ）を変えて、照らされる範囲がどう変わるか見てください。

![Point Light の Inspector](images/point-light-inspector.webp)

![Point Light に照らされた地面](images/point-light-result.png)

## Spot Light

---

**`SpotLight` をアクティブにしてください。**

特定の対象に光を当てたいときに使います。**懐中電灯や、ライブ会場のスポットライト**です。
**Inner / Outer Spot Angle**（円錐の広がり）を変えると、照らす範囲の形が変わります。

![Spot Light の Inspector](images/spot-light-inspector.webp)

![Spot Light に照らされた球](images/spot-light-result.webp)

## Area Light

---

**`AreaLight` をアクティブにしてください。**

Area Light は**面から光を出す**ライトです。窓や天井の照明パネルのように、
Point Light よりも柔らかく、広がりのある光を表現できます。

> ⚠️ **URP の Area Light は Bake 専用です。** Bake するまでは、置いても何も光りません。
> Area Light を置いたら、次の節の手順で Bake して確かめてください。

![Area Light の Inspector](images/area-light-inspector.webp)

![Area Light を Bake する前](images/area-light-before-bake.png)

![Area Light を Bake した後](images/area-light-after-bake.png)

Bake する前は、Area Light を置いても地面と球は暗いままです。Bake した後は、地面と球に光が当たります。

---

## ライティングを Bake する { #bake }

---

**`PointLight` と `Plane` だけをアクティブにした状態**で進めます。

![Point Light だけ Active にした状態](images/point-light-only-active.png)

1. **Window → Rendering → Lighting** で Lighting ウィンドウを開く

    ![Lighting ウィンドウ](images/lighting-window.png)

2. **Scene** タブの一番下にある **Generate Lighting** を押す

    ![Generate Lighting ボタン](images/generate-lighting-button.png)

3. Bake が終わったら、`PointLight` の中の **Point Light を非アクティブにする**
4. **ライトを消したのに、地面が光ったまま**になっていることを確認する

![ライトを消してもベイクされた光が残っている](images/baked-light-result.png)

これが Bake です。光の計算結果が、**地面のテクスチャ（ライトマップ）として焼き付けられた**ので、
ライトそのものが無くても光が残ります。

### なぜ Bake するのか

---

Bakeすると、重い照明計算の一部を制作時に済ませられます。ゲーム中にもライトマップの読み出しや材質との合成は行うため、計算が完全になくなるわけではありません。
光が何度も跳ね返る柔らかい明るさ（間接光）のように、リアルタイムでは重すぎる計算も、Bake なら使えます。

そのかわり、**焼き付けた光と影は動きません。** 動くオブジェクトに Bake の光を使うと、
物が移動しても影が元の場所に残る、といった不自然な見た目になります。

| | リアルタイム | Bake |
| --- | --- | --- |
| ゲーム中の計算 | 照明をその場で計算 | 保存結果の参照・合成など |
| ライトや物を動かす | 光と影がついてくる | 光と影が残ったまま |
| 向いているもの | キャラクター・動く物・太陽 | 地形・建物などの動かない物 |

> キャラクターなど動く物は Directional Light のリアルタイムの光と影で照らし、
> 地形や建物のような動かない物には Bake を使う、という組み合わせが基本です。

### Bake の対象になるもの

---

ライトマップへ焼くメッシュでは、**Contribute GI**に加え、Rendererの**Receive Global Illumination**、ライトマップ用UVなどを確認します。動く物体へ間接光を渡す場合は、後述のProbeを使います。
地面が光らないときは、まずここを確認してください。

### Bake したデータの扱い

---

Bake すると、**Scene ファイルと同じ階層に、Scene と同じ名前のフォルダ**が作られます。
このシーンなら `Section3-Graphics/Lighting/Lighting_Sample/` です。中には `LightingData.asset` とライトマップの画像が入っています。

![ベイクで生成された Lighting フォルダ](images/lighting-data-folder.png)

> ⚠️ **Bake した結果は、ライトを動かしても変わりません。** 焼き付けた時点の光のままです。
> ライトの位置や色を変えたら、もう一度 **Generate Lighting** を押してください。

Bake した光を消したいときは、Lighting ウィンドウの **Generate Lighting** 横の ▼ から **Clear Baked Data** を選びます。
削除・更新されるのは生成したライティングデータです。フォルダ内の他のアセットまで削除されるとは限らないため、Projectウィンドウで結果を確認します。

![ベイクデータのクリア](images/clear-baked-data.png)

---

## Reflection Probe

---

**`Reflection Probe` をアクティブにしてください。**

Reflection Probe は、**周りの景色を撮影して、反射として映り込ませる**コンポーネントです。
金属や水面のような、周りが映り込む表現に使います。

Hierarchy で右クリック → **Light → Reflection Probe** で作成できます。

![Reflection Probe の作成](images/create-reflection-probe.png)

![ReflectionProbe コンポーネント](images/reflection-probe-component.png)

Scene ビューで**薄い黄色の箱**で表示されている範囲が、Reflection Probe が影響する範囲です。

### 映り込ませるもの：Static

---

Reflection Probe に**映り込む側**のオブジェクトは、このBaked Probeの例では、**Reflection Probe Static**を確認します。CustomやRealtimeでは取り込み方が異なり、すべてのProbeに共通する条件ではありません。
シーンの `StaticCube` と `NoStaticCube` を見比べてください。床に映るのは `StaticCube` だけです。

![Reflection Probe Static の設定](images/reflection-probe-static.png)

### 映り込みを受けるもの：Metallic と Smoothness

---

**映り込みを受ける側**（このシーンでは床の `ReflectionGround`）は、Material を鏡のような設定にします。
Smoothnessを上げると反射が鋭くなり、低いと広がります。Metallicは金属か非金属かという材質の違いを表し、単なる「反射の強さ」ではありません。非金属にも反射はあります。

![Metallic と Smoothness の設定](images/metallic-smoothness-settings.png)

> Reflection Probe も、初期設定（Type：Baked）では **Bake したときに景色を撮影**します。
> 設定が終わったら、最後に Generate Lighting を押してください。

---

## Skybox { #skybox }

---

`Reflection Probe` を非アクティブに戻し、**`Skybox` をアクティブにしてください。**

背景を夕焼けに変えたのに、キャラクターが昼のように白く見える。空に太陽があるのに、影が逆の方向へ伸びる。
これは、**背景として見える空と、物体を照らす光が別々の設定**だからです。

Skybox は、何も物がない方向に描かれる背景です。十分に遠い空は、少し移動したくらいでは見え方が変わりません。
そこで Skybox は、位置ではなく**視線の方向**から背景の色を決めます。

| 表現 | データの考え方 |
| --- | --- |
| 6面・Cubemap | 前後左右上下の方向を6枚の画像に記録する |
| パノラマ | 全周の方向を1枚の画像へ展開する |
| Procedural | パラメータと計算で空を生成する |

このシーンでは、Unity 標準の **Default-Skybox**（Procedural）を使っています。

### Skybox が影響する3つのもの

---

Skybox は **Window → Rendering → Lighting** の **Environment** タブにある **Skybox Material** で設定します。
ここに入れた Skybox は、背景だけでなく照明の入力にも使われます。

![Lighting ウィンドウの Environment タブ](images/lighting-environment-tab.webp)

```mermaid
flowchart TD
    S["Skybox Material"] --> B["背景として描く"]
    S --> E["環境光の入力<br>Environment Lighting"]
    S --> R["環境反射の入力<br>Environment Reflections"]
    L["Directional Light"] --> D["直接光と影"]
    E --> O["物体の見た目"]
    R --> O
    D --> O
```

Skybox Material を `SkyboxSunset` に差し替えると、背景の空が変わります。同時に、`SphereLit` の暗い側の色（環境光）も変わります。
一方、直接光と影は Directional Light が決めているので、Skybox を変えただけでは変わりません。

![Default-Skybox のとき](images/skybox-default.png)

![SkyboxSunset に差し替えた直後](images/skybox-sunset-before-generate.png)

鏡面の球 `SphereMirror` に映る景色（環境反射）は、差し替えただけでは昼の空のままです。
環境反射は Bake されたデータとして保存されているので、Lighting ウィンドウの **Generate Lighting** で作り直したときに夕焼けの空へ変わります。

![SkyboxSunset で Generate Lighting を押した後](images/skybox-sunset-after-generate.png)

> ⚠️ Generate Lighting は、そのときアクティブな物とライトでシーン全体の Bake をやり直します。`PointLight` グループで Bake したライトマップも作り直されるので、実演の後は Default-Skybox に戻して、[ライティングを Bake する](#bake) の状態で Bake し直してください。

| 見るところ | 決めている設定 |
| --- | --- |
| 背景の空 | Skybox Material |
| 球の暗い側の色 | Environment Lighting の **Source**（Skybox / Gradient / Color） |
| 鏡面の球に映る景色 | Environment Reflections の **Source**（Skybox / Custom）。Generate Lighting で更新 |
| 明るい側の色と影の向き | Directional Light の色・Intensity・回転 |

> 夕焼けの空にしたら、Directional Light の色もオレンジ寄りにして、強さを下げてみてください。
> 空と直接光を揃えて、初めて「夕方の場面」に見えます。

### 空の太陽と Directional Light

---

Procedural の Skybox は、Environment タブの **Sun Source** に指定したライトの向きに太陽を描きます。
Sun Source が空のときは、シーンで一番明るい Directional Light が使われます。

`Skybox` の中の Directional Light を回転させて、**空の太陽と、球の明るい面と、影の向きが一緒に動く**ことを確かめてください。

> ⚠️ Skybox の設定は**シーン全体の設定**です。GameObject ではないので、グループを非アクティブにしても元に戻りません。
> 確認が終わったら、Skybox Material を **Default-Skybox** に戻してください。

---

## Fog { #fog }

---

`Skybox` を非アクティブに戻し、**`Fog` をアクティブにしてください。**

Fog（霧）は、**カメラから遠い物ほど、色を霧の色に近づける**表現です。
奥行きを感じさせたり、場面の空気（朝もや・夜の闇・砂ぼこり）を作ったりするのに使います。

Fog も Skybox と同じく、Lighting ウィンドウの **Environment** タブ → **Other Settings** の **Fog** で設定します。
このシーンでは Mode を **Linear**、Start を 5、End を 60 にしてあります。チェックを入れてから、手前の `Pillar_10m` と奥の `Pillar_50m` の見え方を比べてください。

![Fog の設定](images/fog-settings.webp)

![Fog なしの柱](images/fog-none-result.png)

![Linear の Fog を掛けた柱](images/fog-linear-result.png)

| 設定 | 内容 |
| --- | --- |
| **Color** | 霧の色。遠くの物はこの色に近づく |
| **Mode** | 距離に対して、霧の色をどう混ぜていくか |
| **Start / End** | Linear のとき。Start から霧がかかり始め、End で霧の色だけになる |
| **Density** | Exponential / Exponential Squared のとき。霧の濃さ |

| Mode | 霧のかかり方 |
| --- | --- |
| **Linear** | Start から End まで、距離に比例して濃くなる |
| **Exponential** | 近くから少しずつかかり、遠くへ行くほどなだらかに濃くなる |
| **Exponential Squared** | 近くはほとんどかからず、ある距離から急に濃くなる |

![Fog の Mode の選択](images/fog-mode-dropdown.png)

![Exponential Squared の Fog を掛けた柱](images/fog-exp2-result.png)

Fog は、画面の点ごとにカメラからの距離を使って混ぜる割合を決めるだけなので、ライトを増やすことに比べると軽い処理です。
遠くの景色を霧で隠して、細かく作り込まなくて済むようにする使い方もあります。

> ⚠️ URP の Fog は、**Skybox には掛かりません。** 霧が濃いのに空だけはっきり見えると、遠くの柱が背景から浮いて見えます。
> Fog の Color を空の地平線あたりの色に寄せるか、Camera の **Background Type** を **Solid Color** にして霧と同じ色にします。

> ⚠️ Fog も**シーン全体の設定**です。確認が終わったら、Fog のチェックを外してください。

Skybox と Fog を組み合わせた場面づくりは、[３−３ 空と霧で、同じ場所を別の時間帯に見せる](../problems/s3/s3-3.md)で扱います。

---

## Light Probe（紹介）

---

この単元では扱いませんが、**動くオブジェクトにも Bake した光を当てる**仕組みとして Light Probe があります。
Bake した地形の明るさを、空間のあちこちに置いた「点」で記録しておき、キャラクターがその近くを通ると同じ明るさで照らします。

Unity 6 からは、点を自動で配置してくれる **Adaptive Probe Volumes** も使えます。3D のステージを作るときに調べてみてください。

- [Unity 6 で新たなグローバルイルミネーションを適用する方法（Unity ブログ）](https://unity.com/ja/blog/engine-platform/new-ways-of-applying-global-illumination-in-unity-6)

---

## 🧯 うまくいかないとき

---

| 症状 | 原因と対処 |
| --- | --- |
| Area Light を置いても**何も光らない** | URP の Area Light は Bake 専用。Generate Lighting を押す |
| Bake したのに**地面が光らない** | 地面の **Static（Contribute GI）** にチェックが入っていない |
| ライトを動かしても**光が変わらない** | Mode が Baked。もう一度 Bake するか、Realtime に変える |
| キャラクターが動くと**影が元の場所に残る** | 動く物に Bake の影を使っている。動く物は Realtime の光で照らす |
| 床に**何も映り込まない** | 映る側に Reflection Probe Static がない／床の Metallic・Smoothness が低い／Bake していない |
| 光と影が**入り混じって、何の結果か分からない** | 演習シーンのグループを複数同時に開いている。1つずつ開く |
| Scene ビューでは空が見えるのに、**Game ビューでは単色** | Camera の Background Type が Skybox になっていない |
| 空を変えたのに、**球の暗い側や映り込みが変わらない** | Environment Lighting・Environment Reflections の Source を確認する。変わらなければ Generate Lighting を押す |
| 夕焼けの空なのに、**昼のように白い光**が当たる | Directional Light の色と強さは別の設定。空に合わせて変える |
| Fog にチェックを入れても**霧が出ない** | Scene ビュー上部の効果の表示（Fog）がオフになっている／霧の距離や濃さが、柱までの距離に合っていない |
| 霧の中で**空だけがはっきり見える** | URP の Fog は Skybox に掛からない。Fog の色を空に寄せるか、背景を霧と同じ単色にする |
| 他のグループを開いても**空や霧が戻らない** | Skybox と Fog はシーン全体の設定。Default-Skybox に戻し、Fog のチェックを外す |

---

## まとめ

---

- Directional Light は**シーン全体を照らす主光源**。位置ではなく**向き**で結果が決まる
- 光の見た目は、ライトだけでなく**受ける側（Material・MeshRenderer）**の設定でも決まる
- **動かない物**を照らす光は、基本的に **Bake** する
- **Reflection Probe** は、周りの景色の映り込みを作る
- **Skybox** は背景だけでなく、環境光と環境反射の入力にもなる。直接光と影は Directional Light が決める
- **Fog** は、カメラから遠い物ほど霧の色に近づける。URP では Skybox には掛からない

---

## 🔗 参考リンク

---

- [Lighting（Unity Manual）](https://docs.unity3d.com/Manual/LightingOverview.html)
- [Light コンポーネント](https://docs.unity3d.com/Manual/class-Light.html)
- [Reflection Probes](https://docs.unity3d.com/Manual/ReflectionProbes.html)
- [Skybox の作成](https://docs.unity3d.com/6000.3/Documentation/Manual/skyboxes-using.html)
- [Lighting ウィンドウ](https://docs.unity3d.com/6000.3/Documentation/Manual/lighting-window.html)

---

[シラバス](../index.md) ｜ 次の単元：[Shader](shader.md)
