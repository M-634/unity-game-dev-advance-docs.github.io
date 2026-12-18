# グラフィックス基礎④ PostProcess：画面を仕上げる

[シラバス](../index.md) ｜ 章の課題：[3章の課題](../problems/s3/index.md)

## 概要

---

夜の街に光る看板を置いたのに、ただの水色の板にしか見えない。ライトも Material も整えたのに、画面全体がのっぺりして、主人公に目が行かない。
こうした問題は、物体1つ1つの設定をいくら直しても解決しにくいものです。

[Lighting](lighting.md)・[Shader①](shader.md)・[Shader②](pbr-toon.md) では、**物体ごと**に光と色を決めてきました。
この回では、それらを描き終わった**画面全体を1枚の画像として加工する** PostProcess（ポストプロセス）を扱います。写真をアプリで明るくしたり、周りを暗くしたりするのと同じ考え方です。

この回の目標は次の3つです。

- URP の PostProcess を、Volume と Profile を使って画面にかけられる
- Bloom・Color Adjustments・Vignette などの主な種類と、使いどころが分かる
- Fullscreen Shader Graph と Full Screen Pass Renderer Feature で、**自作の全画面エフェクトを1つ作れる**

## 演習の準備 { #setup }

---

| 用途 | シーン |
| --- | --- |
| **使用シーン** | `Assets/Application/Section3-Graphics/PostProcess/PostProcess_Work.unity` |
| **完成見本** | `Assets/Application/Section3-Graphics/PostProcess/PostProcess_Sample.unity` |

どちらのシーンも、夜の通りを想定した同じ配置です。`PostProcess_Work` には Volume がなく、カメラの Post Processing もオフになっています。`PostProcess_Sample` は、この回で扱う設定をすべて入れた完成見本です。

| GameObject | 中身 |
| --- | --- |
| `Stage` | 地面・奥の壁・左右の建物・木箱 |
| `Subject` | 主役に見立てたオレンジのカプセル `Character`。`PostProcess_Sample` では Play 中に WASD で動かせる |
| `GlowObjects` | 青く光る看板2枚（`NeonSign_Blue_L`・`NeonSign_Blue_R`）、街灯2本（`Lamp_Warm_L`・`Lamp_Warm_R`）と、その近くの Point Light |
| `Directional Light` | 弱い青みの月明かり |
| `Main Camera` | 通りを正面から見るカメラ |
| `Global Volume` | `PostProcess_Sample` だけにある。Profile は `PostProcess_Sample_Profile` |
| `WaveZone_Volume` | `PostProcess_Sample` だけにある Local Volume。奥の青い床（`WaveZone_Floor`）の範囲に `Character` が入ると、画面が波打つ |

| 素材（`Assets/Application/Section3-Graphics/PostProcess/`） | 内容 | 使う節 |
| --- | --- | --- |
| `PostProcess_NeonBlue.mat`・`PostProcess_LampWarm.mat` | 明るさ1を超える Emission を持つ、看板と街灯の Material | [Bloom](#bloom) |
| `PostProcess_Sample_Profile.asset` | Tonemapping・Bloom・Color Adjustments・Vignette を入れた Profile の見本 | [Volume と Profile](#volume) |
| `PostProcess_Work_Renderer.asset` | 演習用の Renderer。`PC_Renderer` と同じ Screen Space Ambient Occlusion だけが入っていて、自作エフェクトはまだ入っていない | [演習](#exercise) |
| `PostProcess_Sample_Renderer.asset` | 見本用の Renderer。`PostProcess_WaveZone.mat` を使う Full Screen Pass Renderer Feature 入り | [自作エフェクトの仕組み](#custom) |
| `PostProcess_Wave.shadergraph`・`PostProcess_Wave.mat` | 画面を横に波打たせる Fullscreen Shader Graph の見本と、その Material | [演習](#exercise) |
| `PostProcess_Sample_WaveZoneProfile.asset` | `WaveZone_Volume` の Profile。自作の Override「Wave」だけが入っている | [Global と Local](#global-local) |
| `PostProcess_WaveZone.mat`・`PostProcess_WaveZoneFloor.mat` | Local Volume の波に使う Material（Shader は `PostProcess_Wave`）と、範囲を示す青い床の Material | [Global と Local](#global-local) |
| `Scripts/WaveVolume.cs`・`Scripts/WaveVolumeDriver.cs` | 自作の Override「Wave」と、その値を波の Material に渡すスクリプト | [Volume の値で自作エフェクトを動かす](#custom-volume) |
| `Scripts/CharacterKeyboardMover.cs` | `Character` を WASD で動かすだけのスクリプト | [Global と Local](#global-local) |

!!! note "この回の Renderer は登録済み"
    URP Asset（`Assets/Settings/PC_RPAsset.asset` と `Mobile_RPAsset.asset`）の **Renderer List** には、この回の専用 Renderer が登録してあります。
    0番は既存の `PC_Renderer`、1番は `PostProcess_Work_Renderer`、2番は `PostProcess_Sample_Renderer` です。
    ほかのシーンのカメラは0番のままなので、見た目は変わりません。URP Asset は全員で共有する設定なので、Renderer List を書き換えないでください。

> 見本は**答え**です。まず自分で作ってから、うまくいかないときに開いて見比べてください。

## 授業の進め方

---

1. `PostProcess_Sample` を開き、Volume をオフ／オンして、PostProcess で画面がどれだけ変わるかを見る。
2. 「画面を画像として仕上げる」考え方と、物体ごとの設定との違いを確認する。
3. `PostProcess_Work` で Global Volume を作り、Tonemapping・Bloom・Color Adjustments・Vignette を順に足す。
4. `PostProcess_Sample` を Play し、WASD で `Character` を青い床へ動かして、Global と Local の違いを見る。
5. 主な PostProcess の種類と、使いどころを知る。
6. 自作エフェクトの仕組み（Fullscreen Shader Graph → Material → Renderer Feature → Renderer → Camera）と、Profile・Volume・Camera・Renderer のつながりを確認する。
7. 演習：画面を波打たせる全画面エフェクトを1つ作る。

---

## 画面を画像として仕上げる

---

Unity は、カメラに映る物体を1つずつ描いて、1枚の画面（画像）を作ります。
PostProcess は、その**描き終わった画像を入力にして、もう一度ピクセルの色を計算し直す処理**です。

```mermaid
flowchart LR
    A["物体を1つずつ描く<br>Lighting・Shader"] --> B["描き終わった画面<br>1枚の画像"]
    B --> C["PostProcess<br>Bloom・色の調整・Vignette"]
    C --> D["自作の全画面エフェクト"]
    D --> E["画面に表示"]
```

図のように、PostProcess は物体を描き終わった**後**で、画面全体にまとめてかけます。描く順番の細かい話は、次回の [SRP](srp.md) で扱います。

物体ごとの設定と比べると、得意なことがはっきり分かれます。

| | 物体ごとの設定（Lighting・Shader） | PostProcess |
| --- | --- | --- |
| 対象 | 1つ1つの物体 | 描き終わった画面全体 |
| 得意なこと | 形・材質・光の当たり方 | 画面全体の明るさ・色味、光のにじみ、視線の誘導 |
| 例 | 球を金属にする、ライトを置く | 夜らしい青みにする、看板の光をにじませる、画面の四隅を暗くする |

> PostProcess は**仕上げ**です。暗すぎて見えない地形や、読みにくい文字を、PostProcess だけで直そうとしないでください。
> まず全部を外して、Lighting と Material を確認します。

### 明るさ1を超える色（HDR）

---

このプロジェクトの URP の設定（`PC_RPAsset` の HDR がオン）では、画面を描く途中の画像は**明るさ1（真っ白）を超える値**も持てます。これを **HDR** といいます。
看板の Material（`PostProcess_NeonBlue`）の **Emission** は、色の Intensity を上げて、明るさ1を大きく超える値にしてあります。

モニターは1を超える明るさを表示できないので、最後にどこかで表示できる範囲へ収めます。この「1を超えた部分」を使うのが、次に出てくる **Bloom** と **Tonemapping** です。

---

## Volume と Profile { #volume }

---

URP の PostProcess は、**Volume** という GameObject のコンポーネントで設定します。

| 名前 | 役割 |
| --- | --- |
| **Volume** | どこで・どのくらいの強さで、効果をかけるか |
| **Profile** | どの効果を、どんな値でかけるか（アセットとして保存される） |
| **Override** | Profile に追加する効果1つ1つ（Bloom、Vignette など） |

Volume は Profile を読むだけなので、同じ Profile を複数のシーンの Volume で使い回せます。そのぶん、Profile を編集すると、それを使うすべての場所が変わります。

### Volume を置いて効果を足す

---

`PostProcess_Work` を開いて、次の順に進めます。

1. **Main Camera** を選び、Camera の **Rendering** にある **Post Processing** にチェックを入れる。**これを忘れると、Volume を置いても画面は変わりません。**
2. Hierarchy で右クリック → **Volume → Global Volume** を作る。
3. Volume の **Profile** の横にある **New** を押して、Profile を作る。
4. **Add Override** から **Post-processing → Bloom** を選ぶ。
5. Bloom の **Intensity** の左にあるチェックを入れてから、値を変える。

!!! note "画像準備中：カメラと Volume の設定"
    Main Camera の Post Processing のチェックと、Global Volume の Inspector（Profile の New ボタン、Add Override のメニュー）を撮影します。予定画像：`images/postprocess-camera-setting.png`、`images/postprocess-volume-add-override.png`。

> 各項目の左にあるチェックが **Override の印**です。チェックを入れた項目だけが、Profile の値で上書きされます。
> 値を変えたのに画面が変わらないときは、まずこのチェックを確認してください。

### Global と Local { #global-local }

---

| 設定 | 意味 |
| --- | --- |
| **Global** | シーンのどこにカメラがあっても効果がかかる |
| **Local** | Collider で決めた範囲に入ったときだけ効果がかかる（水の中、洞窟の中など） |
| **Blend Distance** | Local のとき、範囲の外側のこの距離から、少しずつ効果を強めていく |
| **Weight** | 効果の強さ。0 で無効、1 で Profile のとおり |
| **Priority** | Volume が重なったときに、どちらを優先するか |

演習で `PostProcess_Work` に作るのは **Global** の Volume です。Weight を 0 と 1 で切り替えると、加工前と加工後を簡単に見比べられます。

Local の動きは、`PostProcess_Sample` で確かめます。

1. `PostProcess_Sample` を開いて **Play** する。
2. **WASD** で `Character` を動かし、奥の青い床（`WaveZone_Floor`）に乗せる。
3. 床に近づくと画面が波打ち始め、床から出ると元に戻る。

![Box の外では Global の効果だけ、Box の中では Local の波も重なる](images/postprocess-cmp-local.png)

左は `Character` が床の外にいるとき、右は床の上にいるときです。左右とも Global Volume の効果（Bloom や Vignette）はかかったままで、右だけに Local Volume の波が重なっています。

見本は次のように組んであります。

| GameObject・設定 | 内容 |
| --- | --- |
| `WaveZone_Volume` | **Mode** を Local にした Volume。**Box Collider**（3 × 2 × 2.5）で範囲を決めている。Blend Distance は 1、Priority は 1 |
| `WaveZone_Volume` の Profile | `PostProcess_Sample_WaveZoneProfile`。自作の Override「Wave」の Amount だけを 0.01 にしている |
| Main Camera の **Volume Trigger** | `Character` |

> Local Volume の範囲に入ったかどうかは、ふつうは**カメラの位置**で判定します。
> この見本のカメラは通りの手前に固定されていて、範囲には入りません。そこで Main Camera の **Environment → Volume Trigger** に `Character` を入れ、**キャラクターの位置**で判定させています。

---

## 主な種類

---

URP には、最初から多くの PostProcess が入っています。ゲームでよく使うものを挙げます。

| 種類 | 何をするか | ゲームでの使いどころ |
| --- | --- | --- |
| **Bloom** | 明るい所の光を、周りへにじませる | 看板・魔法・炎が光って見える |
| **Color Adjustments** | 画面全体の明るさ・コントラスト・彩度・色味を変える | 夜らしい青み、回想シーンのモノクロ |
| **Vignette** | 画面の四隅を暗くする | 中央の主役に目を向けさせる、ダメージ表現 |
| **Tonemapping** | 明るさ1を超える色を、表示できる範囲へなめらかに収める | 明るい所が白く飛びすぎないようにする |
| **Depth of Field** | カメラからの距離に応じて、ピントの外をぼかす | 会話シーンで背景をぼかす |
| **Motion Blur** | カメラの動きに合わせて画面をぶらす | 速いカメラ移動のスピード感 |
| **Chromatic Aberration** | 画面の端ほど色をずらす | 衝撃・混乱などの演出 |
| **Film Grain** | 画面に細かいノイズを乗せる | 古い映像やホラーの雰囲気 |

すべての種類の説明は、Unity マニュアルの [Post-processing in URP](https://docs.unity3d.com/6000.3/Documentation/Manual/urp/post-processing-in-urp.html) にあります。
Profile に追加した順番は、かかる順番とは関係ありません。かける順番は URP が決めています。

`PostProcess_Work` の Volume に、次の4つを1つずつ足して、画面がどう変わるかを確かめてください。数値は `PostProcess_Sample_Profile` の値です。

### Tonemapping

---

| 項目 | 見本の値 | 役割 |
| --- | --- | --- |
| **Mode** | ACES | 明るさの収め方。ACES は映画のような、明暗の差が強い仕上がりになる |

Tonemapping を入れると、画面全体のコントラストと色味が少し変わります。最初に入れておくと、後から足す効果の見え方が安定します。

![Tonemapping の OFF と ON](images/postprocess-cmp-tonemapping.png)

左が効果なし、右が Tonemapping だけをオンにした画面です。暗い所がより暗く締まり、空や壁の青みが深くなっています。

### Bloom { #bloom }

---

| 項目 | 見本の値 | 役割 |
| --- | --- | --- |
| **Threshold** | 1 | この明るさを超えた所だけをにじませる |
| **Intensity** | 1.5 | にじみの強さ |
| **Scatter** | 0.7 | にじみの広がり方 |

看板と街灯の周りがにじみ、光って見えるようになります。Threshold を 1 にしているので、Emission で明るさ1を超えた所だけがにじみ、白っぽい壁などはにじみません。

![Bloom の OFF と ON。下段は看板と街灯の拡大](images/postprocess-cmp-bloom.png)

左が効果なし、右が Bloom だけをオンにした画面です。下段の拡大を見ると、看板の縁と街灯の球の周りに、ぼんやりした光が広がっています。壁や `Character` の輪郭はにじんでいません。

> ⚠️ **Bloom は、周りを照らしません。** 画像の上で光をにじませているだけです。
> 街灯の下の地面が明るいのは、街灯の近くに置いた **Point Light** のおかげです。
> 「光って見える（Bloom）」と「周りが照らされる（Light）」は、別の道具で作ります。

### Color Adjustments

---

| 項目 | 見本の値 | 役割 |
| --- | --- | --- |
| **Post Exposure** | 0.3 | 画面全体の明るさ（写真の露出） |
| **Contrast** | 15 | 明るい所と暗い所の差 |
| **Saturation** | 10 | 色の鮮やかさ。-100 でモノクロになる |
| **Color Filter** | （見本では使っていない） | 画面全体に色を掛け合わせる。青で夜、オレンジで夕方の雰囲気 |

![Color Adjustments の OFF と ON](images/postprocess-cmp-color-adjustments.png)

左が効果なし、右が Color Adjustments だけをオンにした画面です。画面全体が少し明るくなり、看板の水色や建物の壁の赤みが鮮やかになっています。

### Vignette

---

| 項目 | 見本の値 | 役割 |
| --- | --- | --- |
| **Intensity** | 0.35 | 四隅を暗くする強さ |
| **Smoothness** | 0.4 | 暗い所と明るい所の境目のなめらかさ |

四隅が暗くなると、自然と画面中央の `Character` に目が行きます。強くしすぎると、画面の端にいる敵や UI が見えにくくなります。

![Vignette の OFF と ON](images/postprocess-cmp-vignette.png)

左が効果なし、右が Vignette だけをオンにした画面です。地面の手前や空の四隅が暗くなり、中央が浮き上がって見えます。

### 4つを重ねる

---

![すべて OFF と、4つすべて ON](images/postprocess-cmp-all.png)

左がすべて OFF、右が `PostProcess_Sample_Profile` の4つをすべてオンにした画面です。1つ1つは小さな変化でも、重ねると、夜の通りで看板と街灯が光り、中央の `Character` に目が行く画面になります。

---

## 自作エフェクトの仕組み { #custom }

---

URP に入っていない効果は、自分で作って画面にかけられます。この回では、Unity 6 の URP で Shader Graph だけで作れる方法を使います。

```mermaid
flowchart LR
    G["Fullscreen Shader Graph<br>画面の色の計算"] --> M["Material"]
    M --> F["Full Screen Pass<br>Renderer Feature"]
    F --> R["Renderer<br>PostProcess_Work_Renderer"]
    R --> C["Main Camera<br>Renderer を選ぶ"]
```

図の左から順に、次の5つをつなぎます。

| 部品 | 役割 |
| --- | --- |
| **Fullscreen Shader Graph** | 画面のピクセル1つ1つの色を決める Shader Graph。描き終わった画面を読み込んで加工する |
| **Material** | Shader Graph に渡す値（強さ・速さなど）をまとめたもの。第2回と同じ |
| **Full Screen Pass Renderer Feature** | 「この Material で、画面全体をもう一度描く」という処理を、描画の流れに追加する部品 |
| **Renderer**（Universal Renderer Data） | カメラが画面をどう描くかの設定。Renderer Feature はここに追加する |
| **Camera** | どの Renderer で描くかを、**Rendering → Renderer** で選ぶ |

### 画面も1枚のテクスチャ

---

[第2回の UV Scroll](shader.md#fragment) では、**Sample Texture 2D** にテクスチャと UV を渡して色を読み、Tiling And Offset で UV をずらすとテクスチャがずれることを見ました。

Fullscreen Shader Graph では、テクスチャの代わりに**描き終わった画面**を読みます。読むためのノードが **URP Sample Buffer** です（Source Buffer を **Blit Source** にする）。

| 第2回（物体の Shader） | この回（全画面の Shader） |
| --- | --- |
| Sample Texture 2D でテクスチャを読む | URP Sample Buffer で**画面**を読む |
| UV は物体に貼るテクスチャの位置 | UV は**画面上の位置**（左下が (0, 0)、右上が (1, 1)） |
| UV をずらすと、テクスチャがずれる | UV をずらすと、**画面がずれる** |

画面上の位置は **Screen Position** ノードで取り出せます。つまり、第2回と同じ考え方で「画面を読む位置をずらす」と、画面全体をゆがませる効果が作れます。

### 専用の Renderer を使う理由

---

Renderer Feature は、その Renderer を使う**すべてのカメラ**にかかります。
プロジェクト共通の `PC_Renderer` に追加すると、ほかの章のシーンまで画面がゆがんでしまいます。そこでこの回は、PostProcess フォルダの専用 Renderer に追加し、カメラ側でその Renderer を選びます。

| | Volume の PostProcess | 自作の全画面エフェクト |
| --- | --- | --- |
| 設定する場所 | シーンの Volume（Profile） | Renderer に追加した Renderer Feature |
| 強さの変え方 | Volume の Weight、Profile の値 | Material の値 |
| オン／オフ | Volume のオン／オフ | Renderer Feature の名前の横のチェック |

### Profile・Volume・Camera・Renderer のつながり { #reference }

---

`PostProcess_Sample` で、どの部品がどれを参照しているかをまとめます。

```mermaid
flowchart TB
    CAM["Main Camera<br>Volume Trigger: Character"]
    GV["Global Volume"]
    LV["WaveZone_Volume（Local）"]
    GP["PostProcess_Sample_Profile"]
    LP["PostProcess_Sample_WaveZoneProfile"]
    RP["PC_RPAsset の Renderer List"]
    REN["PostProcess_Sample_Renderer"]
    FEAT["Full Screen Pass Renderer Feature"]
    MAT["PostProcess_WaveZone.mat"]
    SG["PostProcess_Wave.shadergraph"]
    DRV["WaveVolumeDriver"]
    CAM -. "集めて混ぜる" .-> GV
    CAM -. "範囲内なら集める" .-> LV
    GV --> GP
    LV --> LP
    CAM -- "Renderer: 2" --> RP
    RP --> REN
    REN --> FEAT
    FEAT --> MAT
    MAT --> SG
    LP -. "Wave の値" .-> DRV
    DRV -- "_Amount を書き込む" --> MAT
```

図は、上の Main Camera から分かれています。左右の点線が Volume と Profile の流れ（左が Global、右が Local）、中央の実線が Renderer から Shader Graph までの流れです。点線は「毎フレーム値を読む」つながり、実線は Inspector の欄で参照しているつながりです（`WaveVolumeDriver` は Main Camera に付いています）。

- **Volume → Profile**：Volume は Profile を参照するだけです。効果の中身（Bloom の強さなど）は Profile のアセットに入っています。
- **Camera → Volume**：カメラは、毎フレーム Global の Volume と、Volume Trigger（見本では `Character`）が範囲に入っている Local の Volume を集め、Weight と Priority に従って値を混ぜます。Volume からカメラを指定するのではなく、**カメラ側が Volume を集める**向きです。
- **Camera → Renderer**：カメラは Renderer を直接持たず、URP Asset の **Renderer List の番号**で選びます。Renderer に入れた Renderer Feature は、その Renderer を使うカメラにだけかかります。
- **Renderer Feature → Material → Shader Graph**：Full Screen Pass は、Pass Material に入れた Material で画面全体を描き直します。Material の Shader が Fullscreen Shader Graph です。

Volume の Override（Bloom など）は URP が自分で読み取って画面にかけます。一方、Renderer Feature の Material は Volume を読みません。そこで見本では、`WaveVolumeDriver` が Volume の結果を Material に渡して、2つの流れをつないでいます。

### Volume の値で自作エフェクトを動かす（概要） { #custom-volume }

---

ここは仕組みを知るための読み物です。演習では作りません。

`WaveZone_Volume` の Profile に入っている「Wave」は、URP に最初から入っている Override ではなく、スクリプトで追加した**自作の Override** です。

| スクリプト | 役割 |
| --- | --- |
| `WaveVolume.cs` | `VolumeComponent` を継承したクラス。Add Override のメニューに **Section3 → Wave** として出てくる。持っている値は `amount`（波の強さ）だけ |
| `WaveVolumeDriver.cs` | Main Camera に付ける。毎フレーム、Volume Trigger（`Character`）の位置で Volume を混ぜて Wave を読み、その `amount` を `PostProcess_WaveZone.mat` の `_Amount`（Shader Graph の Amount）に書き込む |

```csharp
public sealed class WaveVolume : VolumeComponent
{
    public ClampedFloatParameter amount = new ClampedFloatParameter(0f, 0f, 0.03f);
}
```

```csharp
VolumeManager.instance.Update(_stack, trigger, layerMask);
var wave = _stack.GetComponent<WaveVolume>();
_waveMaterial.SetFloat(AmountId, wave != null ? wave.amount.value : 0f);
```

`_stack` は、このスクリプト専用に作った Volume の入れ物です。URP がカメラごとに使う入れ物（`VolumeManager.instance.stack`）は、Play 中に開いている Scene ビューのカメラにも上書きされます。そこで、Volume Trigger の位置で自分専用に混ぜ直してから読んでいます。

`ClampedFloatParameter` の値は、Volume の Blend Distance や Weight に合わせて混ざります。そのため、`Character` が床に近づくと Amount が 0 から 0.01 へ少しずつ増え、波がだんだん強くなります。混ざった値は、Play 中に Main Camera の `WaveVolumeDriver` の「いま混ざっている Wave の Amount」の欄で確かめられます（Volume の Inspector に出ているのは Profile の値なので、Play 中も変わりません）。

この見本は、画面を描き直す部分に Shader Graph と Full Screen Pass Renderer Feature を使い、C# は値を渡すだけにしています。描き直す処理そのもの（Renderer Feature と Shader）を C# と HLSL で書く方法は、この回では扱いません。

---

## 演習：画面を波打たせるエフェクトを作る { #exercise }

---

水の中や熱気の中のように、**画面全体が横にゆらゆらと波打つ**エフェクトを作ります。

考え方は「**画面を読む位置（UV）を、縦の位置と時間に合わせて左右にずらす**」です。
第2回で球を膨らませたときの「Time を Sine に通すと、行ったり来たりする値になる」も使います。

### 1. カメラの準備

---

1. `PostProcess_Work` の **Main Camera** を選ぶ。
2. **Rendering → Renderer** を `PostProcess_Work_Renderer` にする。
3. **Post Processing** にチェックが入っていることを確認する。

### 2. Fullscreen Shader Graph を作る

---

Project ウィンドウで右クリック → **Create → Shader Graph → URP → Fullscreen Shader Graph** を選び、名前を `MyWave` にします。

まず、**画面をそのまま映すだけ**のグラフを作ります。

1. **URP Sample Buffer** ノードを作り、**Source Buffer** を **Blit Source** にする。
2. URP Sample Buffer の **Output** を、Fragment の **Base Color** につなぐ。
3. 左上の **Save Asset** を押す。

この時点では、画面は何も変わらないのが正解です。

### 3. 画面に追加する

---

1. `MyWave` を右クリック → **Create → Material** で Material を作る。
2. Project ウィンドウで `PostProcess_Work_Renderer` を選び、Inspector の **Add Renderer Feature** → **Full Screen Pass Renderer Feature** を選ぶ。
3. 追加した Renderer Feature の **Pass Material** に、作った Material を入れる。
4. **Injection Point** を **After Rendering Post Processing** にする（Volume の効果をかけた後に、この効果をかける）。

!!! note "画像準備中：Renderer Feature の設定"
    `PostProcess_Work_Renderer` の Inspector で、Full Screen Pass Renderer Feature を追加し、Pass Material と Injection Point を設定した状態を撮影します。予定画像：`images/postprocess-renderer-feature.png`。

### 4. 画面をずらしてみる

---

1. **Screen Position** ノードと **Tiling And Offset** ノードを作る。
2. Screen Position の **Out** を Tiling And Offset の **UV** に、Tiling And Offset の **Out** を URP Sample Buffer の **UV** につなぐ。
3. Tiling And Offset の **Offset** に (0.05, 0) を手で入れて、Save Asset を押す。

画面全体が少し横にずれれば、「UV をずらすと画面がずれる」ことが確かめられています。確かめたら Offset を (0, 0) に戻します。

### 5. 波にする

---

縦の位置ごとにずらす量を変えると、画面が波打ちます。

```mermaid
flowchart LR
    SP["Screen Position"] --> SPL["Split<br>G（縦の位置）"]
    SPL --> M1["Multiply<br>× Frequency"]
    T["Time"] --> M2["Multiply<br>× Speed"]
    M1 --> ADD["Add"]
    M2 --> ADD
    ADD --> SIN["Sine<br>-1〜1 を行き来"]
    SIN --> M3["Multiply<br>× Amount"]
    M3 --> V2["Vector 2<br>X に入れる"]
    V2 --> TO["Tiling And Offset<br>Offset"]
    SP --> TO
    TO --> BUF["URP Sample Buffer<br>UV"]
    BUF --> BC["Base Color"]
```

図の流れは、次のとおりです。縦の位置（Split の G）に Frequency を掛けると、画面の上下で値が変わります。そこに時間を足して Sine に通すと、縦の位置と時間に合わせて -1〜1 を行き来する値になります。それに Amount を掛けて小さくし、Vector 2 の X（横方向）に入れて Offset に渡します。

Blackboard に、次の3つの Float プロパティを作ります。

| プロパティ | 初期値 | 役割 |
| --- | --- | --- |
| `Frequency` | 30 | 波の細かさ。大きいほど、縦に短い間隔で波打つ |
| `Speed` | 3 | 波が流れる速さ |
| `Amount` | 0.005 | 横にずらす量。画面の幅を1としたときの割合 |

> Amount は**とても小さな値**にします。0.1 にすると、画面の幅の1割もずれてしまい、何が映っているか分からなくなります。

Save Asset を押したら、**Play** して画面が波打つかを確かめます。Time は時間とともに増える値なので、止まっている画面では波が流れません。

> ここは**自分で考えて作ってください。** うまくいかないときは、次の順で確かめます。
>
> 1. URP Sample Buffer だけをつないだとき、画面が元のまま映るか
> 2. Offset に数値を手で入れたとき、画面がずれるか
> 3. Sine の代わりに Split の G だけを Offset の X に（Multiply で小さくして）つないだとき、画面が斜めにゆがむか
> 4. Time をつないで Play したとき、波が流れるか

> 見本：`PostProcess_Wave.shadergraph`（Material は `PostProcess_Wave.mat`）。演習と同じく、Amount 0.005 で常に波打つ設定です。
> `PostProcess_Sample` の Renderer Feature は、同じ Shader Graph を使う `PostProcess_WaveZone.mat` を使い、[Local Volume](#global-local) の範囲に入ったときだけ波打つようにしてあります。

![Volume の効果と、Amount 0.005 の波を両方かけた画面](images/postprocess-wave-result.png)

Volume の4つの効果に、Amount 0.005 の波を重ねた画面です。看板・街灯・建物の縦の線が、横に細かく波打っています。

!!! note "画像準備中：完成したグラフ"
    `PostProcess_Wave.shadergraph` のグラフ全体を撮影します。予定画像：`images/postprocess-wave-graph.png`。

---

## 見た目と負荷

---

PostProcess は、画面のピクセルすべてに計算を行います。解像度が上がるほど、計算するピクセルが増えます。
Bloom のように画像を何度もぼかす処理や、効果を重ねすぎた画面は、そのぶん重くなります。必要な効果だけを入れ、見た目が目的に合っているかを、効果をオフにした画面と見比べながら決めてください。

---

## 🧯 うまくいかないとき

---

| 症状 | 原因と対処 |
| --- | --- |
| Volume を置いても**画面が変わらない** | Main Camera の **Post Processing** のチェックが外れている／Volume に Profile が入っていない |
| 値を変えても**変わらない** | その項目の左にある Override のチェックが入っていない |
| Local の Volume の範囲に**入っても変わらない** | Volume に Collider が付いていない／カメラの Volume Trigger の位置が範囲に入っていない（未設定ならカメラ自身の位置で判定する） |
| **Bloom がかからない** | 光らせたい所の明るさが Threshold を超えていない。Emission の色の Intensity を上げる |
| 光って見えるのに**周りが照らされない** | Bloom は周りを照らさない。Point Light などを置く |
| Renderer の一覧に **`PostProcess_Work_Renderer` が出てこない** | Unity のプロジェクトが最新でない。プロジェクトを最新にしてから開き直す。それでも出ないときは講師に確認する |
| 自作エフェクトが**画面に出ない** | カメラの Renderer が違う／Renderer Feature に Pass Material が入っていない／Save Asset を押していない |
| 画面が**真っ黒・ピンク**になる | URP Sample Buffer の Source Buffer が Blit Source になっていない／Shader Graph にエラーがある |
| 画面が**ずれすぎて何も分からない** | Amount が大きすぎる。0.005 くらいから試す |
| 波が**流れない** | Play していない。Time は再生中に増えていく |

---

## まとめ

---

- PostProcess は、**描き終わった画面を1枚の画像として加工する**仕上げの処理
- URP では **Volume**（どこで・どのくらい）と **Profile**（どの効果を・どんな値で）で設定する。カメラの **Post Processing** のチェックも必要
- **Global** はどこでも、**Local** は Collider の範囲に入ったときだけかかる。範囲の判定はカメラの Volume Trigger の位置で行う
- **Bloom** は明るさ1を超えた所をにじませる。周りを照らすのは Light の仕事
- **Color Adjustments** で画面全体の色味を、**Vignette** で視線を整える
- 自作エフェクトは、**Fullscreen Shader Graph → Material → Full Screen Pass Renderer Feature → Renderer → Camera** の順につなぐ
- 全画面の Shader でも、第2回と同じく **UV をずらせば読む位置がずれる**

次の [SRP](srp.md) では、Lighting・Shader・PostProcess が、1フレームの中でどの順番で描かれているかを見ていきます。

---

## 🔗 参考リンク

---

- [Post-processing in URP](https://docs.unity3d.com/6000.3/Documentation/Manual/urp/post-processing-in-urp.html)
- [Understand volumes in URP](https://docs.unity3d.com/6000.3/Documentation/Manual/urp/Volumes.html)
- [Create a low-code custom post-processing effect in URP](https://docs.unity3d.com/6000.3/Documentation/Manual/urp/post-processing/post-processing-custom-effect-low-code.html)
- [Full Screen Pass Renderer Feature reference](https://docs.unity3d.com/6000.3/Documentation/Manual/urp/renderer-features/renderer-feature-full-screen-pass.html)
- [URP Sample Buffer Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/URP-Sample-Buffer-Node.html)

---

[シラバス](../index.md) ｜ 前の単元：[Shader②：PBR とセルルック](pbr-toon.md) ｜ 次の単元：[SRP](srp.md)
