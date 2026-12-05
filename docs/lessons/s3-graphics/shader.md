# グラフィックス基礎② Shader①：頂点で形を、フラグメントで色を変える

[シラバス](../index.md) ｜ 章の課題：[3章の課題](../problems/s3/index.md)

## 概要

---

攻撃の前に敵の体がふくらむ。水面がゆらゆら揺れる。ベルトコンベアの床が流れ続ける。
こうした動きを、C# のスクリプトで毎フレーム頂点を書き換えたり、少しずつずらした画像を何枚も用意したりして作ると、処理も手間も重くなります。

ゲームでは、こうした表現の多くを **Shader（シェーダー）** で作ります。Shader は GPU の上で、**物の形と色を決めるプログラム**です。
前回の [Lighting](lighting.md) で Lit と Unlit の Material の見た目が違ったのも、使っている Shader が違ったからです。

この回では、Shader が**頂点シェーダー（形を決める）→ フラグメントシェーダー（色を決める）**の順に動くことを押さえ、
Shader Graph で次の2つを作れるようになることが目標です。

- 頂点シェーダーで、球を時間に合わせてふくらませる
- フラグメントシェーダーで、テクスチャを流し続ける（UV Scroll）

Shader の考え方は Unity だけのものではありません。他のゲームエンジンや、Blender・Maya のマテリアル設定にも同じ仕組みがあります。

## 演習の準備 { #setup }

---

| 用途 | シーン |
| --- | --- |
| **使用シーン** | `Assets/Application/Section3-Graphics/ShaderBasics/ShaderBasics_Work.unity`（Sphere と Quad だけを置いたシーン。演習で使う） |
| **完成見本** | `Assets/Application/Section3-Graphics/ShaderBasics/ShaderBasics_Sample.unity` |

完成見本の `ShaderBasics_Sample` には、テーマごとに GameObject のまとまり（グループ）が置いてあります。

| グループ | 中身 | 使う節 |
| --- | --- | --- |
| `VertexSphere` | 時間に合わせてふくらむ球 `InflateSphere` | [頂点シェーダーで球をふくらませる](#vertex-sample) |
| `WavePlane` | 頂点シェーダーで波打つ板 `Plane` | [見本：板を波打たせる](#wave-plane) |
| `UVScroll` | UV を確かめる `UVChecker`、テクスチャが流れる `UVScroller`、表示する区画を切り替える `UVIndex` | [フラグメントシェーダーで UV Scroll](#fragment) |

使う素材は、すべて `Assets/Application/Section3-Graphics/ShaderBasics/` にあります。

| 素材 | 内容 | 使う節 |
| --- | --- | --- |
| `SampleVertexShader.shadergraph` / `.mat` | 球をふくらませる頂点シェーダーの見本 | [頂点シェーダーで球をふくらませる](#vertex-sample) |
| `SampleWaveShader.shadergraph` / `.mat` | 板を波打たせる頂点シェーダーの見本 | [見本：板を波打たせる](#wave-plane) |
| `SampleUVOffsetShader.shadergraph` / `.mat` | Tiling と Offset を手で入れて UV をずらす見本 | [UV 座標](#uv) |
| `SampleUVScrollShader.shadergraph` / `.mat` | 時間で Offset を動かし、テクスチャを流す見本 | [フラグメントシェーダーで UV Scroll](#fragment) |
| `SampleUVIndexShader.shadergraph` / `.mat` | テクスチャを区画に分け、表示する区画を切り替える見本 | [フラグメントシェーダーで UV Scroll](#fragment) |
| `CustomUVChecker_byValle_4K.png` | UV の位置が分かるテクスチャ | [UV 座標](#uv) |

> 見本は**答え**です。演習では `ShaderBasics_Work` で自分の Shader Graph を作り、うまくいかないときに見本を開いて見比べてください。
> 見本の Shader Graph と Material は上書きしないでください。

!!! note "画像準備中：完成見本の全体"
    `ShaderBasics_Sample` を開いたときの Game ビュー（左にふくらむ球、中央に波打つ板、右に UV の板3枚）を載せます。予定画像：`images/shader-sample-overview.png`。

## 授業の進め方

---

1. Shader とは何か、CPU と GPU の違いから確認する。
2. 描画の流れ（頂点シェーダー → ラスタライズ → フラグメントシェーダー）を図で押さえる。
3. Shader の作り方（Shader Graph と HLSL）を比べ、Shader Graph の画面とノードの使い方を見る。
4. Wireframe 表示で、モデルが**頂点と辺**でできていることを確認する。
5. **頂点シェーダー**：`ShaderBasics_Work` の `Sphere` をふくらませる Shader を一緒に作る。`WavePlane` で、同じ考え方で板も動かせることを見る。
6. **フラグメントシェーダー**：`UVScroller` で UV Scroll を実演する。そのあと `ShaderBasics_Work` の `Quad` で、ヒントをもとに自分で作る。

---

## Shader とは？

---

Shader は、画面上の**描画処理を制御するプログラム**で、主に **GPU** で動きます。
ざっくり言えば、**オブジェクトに色をつけたり、形を変化させたりするもの**です。

Unity にはすでに多くの Shader が入っていて、皆さんもすでに使っています。
Material の Inspector の一番上にある **Shader** の欄がそれです。

![Unity デフォルトの Shader 一覧](images/default-shaders-list.png)

> **Material 1つにつき、Shader が必ず1つ付いています。**
> Material は「Shader に渡す値（色・テクスチャ・数値）をまとめたもの」です。
> 前回、Lit と Unlit の Material で Inspector の設定項目が違ったのは、Shader が受け取る値が違うからです。

### 補足：CPU と GPU の違い

---

| | 実行するもの | 得意なこと |
| --- | --- | --- |
| **CPU** | C# のスクリプトなど | 1つ1つの処理が速い。複雑な判断をこなす |
| **GPU** | 描画（Shader） | 単純な計算を、**大量に同時に**こなす |

車で例えると、**CPU はスポーツカー**（乗れる人数は少ないが速い）、**GPU はバス**（たくさんの人をまとめて運ぶ）です。
画面には何十万個もの頂点とピクセルがあり、そのすべてに同じ計算をします。だから GPU の出番です。

---

## 頂点からピクセルまで：描画の流れ { #stage }

---

1つのモデルが画面に出るまでに、GPU はいくつかの段階（ステージ）を順に進みます。この回で扱うのは、Shader Graph で中身を作れる2つのステージです。

```mermaid
flowchart LR
    CPU["CPU<br>C# スクリプト"] -->|"描画の指示"| VS["頂点シェーダー<br>頂点の位置を決める"]
    VS --> R["ラスタライズ<br>三角形を画面の点に分ける"]
    R --> FS["フラグメントシェーダー<br>点ごとの色を決める"]
    FS --> S["画面"]
```

CPU が「このモデルを、この Material で描いて」と指示すると、GPU はまず頂点シェーダーでモデルの頂点1つ1つの位置を決めます。
次のラスタライズで、頂点がつくる三角形を画面の点（フラグメント）に分けます。最後にフラグメントシェーダーが、その点1つ1つの色を決めます。

| ステージ | 1回の計算で扱うもの | 役割 |
| --- | --- | --- |
| **頂点シェーダー（Vertex Shader）** | 頂点1つ | 頂点の位置を動かして、**形**を決める |
| ラスタライズ | 三角形1つ | 三角形が画面のどの点を覆うかを決める。Shader では書き換えない |
| **フラグメントシェーダー（Fragment Shader）** | 画面の点1つ | テクスチャや光の計算をして、**色**を決める |

頂点が持っている値（法線や UV）は、ラスタライズのときに三角形の中でなめらかに混ぜられて、フラグメントシェーダーに届きます。
[補足資料：光の陰影とベクトル](phong.md#diffuse)で見た「**法線 N と光の向き L を比べて明るさを決める**」計算も、この流れの中にあります。N は頂点が持っている法線が混ぜられて届いたもので、L と比べて明るさを決めるのはフラグメントシェーダーです。前回の Lit の Material は、フラグメントシェーダーで点ごとにこの計算をしています。

> GPU には、ほかにも Compute Shader など描画以外の計算に使う Shader があります。この回では、通常のモデルの描画に使う2つのステージに絞ります。

---

## Shader の作り方

---

Unity で Shader を作る方法は、主に2つあります。

| 方法 | 内容 |
| --- | --- |
| **Shader Graph** | ノード（処理の箱）をつないで作る。見た目で確認しながら作れる |
| **HLSL** | `.shader` ファイルに、HLSL というプログラミング言語で書く |

**この回では Shader Graph を使います。**

> HLSL で書く方法は難易度が高く、数学の知識もそれなりに必要です。
> ただし「そういう世界がある」ことは知っておいてください。

### 例：Shader Graph

---

処理のまとまり（ノード）をつなぎ合わせて Shader を作ります。

![Shader Graph の例](images/shader-graph-example.png)

### 例：HLSL

---

```c
Shader "Custom/NewUnlitUniversalRenderPipelineShader"
{
    Properties
    {
        [MainColor] _BaseColor("Base Color", Color) = (1, 1, 1, 1)
        [MainTexture] _BaseMap("Base Map", 2D) = "white"
    }

    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" }

        Pass
        {
            HLSLPROGRAM

            #pragma vertex vert
            #pragma fragment frag

            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            struct Attributes
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionHCS : SV_POSITION;
                float2 uv : TEXCOORD0;
            };

            TEXTURE2D(_BaseMap);
            SAMPLER(sampler_BaseMap);

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                float4 _BaseMap_ST;
            CBUFFER_END

            Varyings vert(Attributes IN)
            {
                Varyings OUT;
                OUT.positionHCS = TransformObjectToHClip(IN.positionOS.xyz);
                OUT.uv = TRANSFORM_TEX(IN.uv, _BaseMap);
                return OUT;
            }

            half4 frag(Varyings IN) : SV_Target
            {
                half4 color = SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, IN.uv) * _BaseColor;
                return color;
            }
            ENDHLSL
        }
    }
}
```

> 読めなくて構いません。**`vert`（頂点）と `frag`（フラグメント）という2つの関数があること**だけ見てください。
> `vert` が返した値（`Varyings`）が、ラスタライズを通って `frag` に渡されます。Shader Graph でやっていることも、中身はこれと同じです。

---

## Shader Graph の基本

---

### Shader Graph を作る

---

Project ウィンドウで `ShaderBasics` フォルダを右クリック → **Create → Shader Graph → URP → Lit Shader Graph** を選びます。

![Lit Shader Graph の作成](images/create-lit-shader-graph.png)

> **URP** のメニューには、Lit のほかに Unlit や Fullscreen などの種類があります。この回では、光の計算を Unity に任せられる **Lit** を使います。
> **Unlit** は陰影を自分で作るときに次回の [Shader②](pbr-toon.md) で、**Fullscreen** は画面全体を加工するときに [PostProcess](postprocess.md) の回で使います。

作った Shader Graph を選び、Inspector の **Open Shader Editor** を押すと、編集ウィンドウが開きます。

![Open Shader Editor](images/open-shader-editor.png)

編集ウィンドウには、次の3つの場所があります。

| 場所 | 役割 |
| --- | --- |
| **Vertex** の箱（右側の上） | 頂点シェーダーの出口。ここにつないだ値が**形**になる |
| **Fragment** の箱（右側の下） | フラグメントシェーダーの出口。ここにつないだ値が**色**になる |
| **Blackboard**（左上） | Material の Inspector から変えられる値（プロパティ）を作る場所 |

作った Shader Graph を Project ウィンドウで右クリック → **Create → Material** すると、その Shader を使った Material ができます。
Material をシーンの GameObject にドラッグして、結果を確認します。

> ⚠️ 編集ウィンドウで変えた内容は、左上の **Save Asset** を押すまでシーンに反映されません。

### ノード（Node）の作成

---

編集ウィンドウの空いている部分を右クリック → **Create Node** で、ノードを選ぶメニューが出ます。
**ノードは、プログラミングでいう1つのメソッドのようなもの**です。

例：Add ノード（足し算）

![Add ノード](images/add-node.png)

左側の入力（A・B）がメソッドの**引数**、右側の **Out** が**戻り値**で、次のノードに渡します。
中身のコードは次のようになっています。

```c
void Unity_Add_float4(float4 A, float4 B, out float4 Out)
{
    Out = A + B;
}
```

Shader は、このノードを組み合わせて作ります。ノードの種類はとても多いので、必要になったときに [Node Library](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Node-Library.html) で探してください。

### 値の流れとして読む

---

Shader Graph は、値を入力して計算し、結果を次の計算へ渡す図です。線をたどるときは、流れている値が「位置なのか、向きなのか、色なのか」を確認します。同じ3つの数値でも、意味が違えば足してよいとは限りません。

位置と法線をどの空間で扱うかは、[補足：座標・法線・UV・色](coordinates-color.md)で説明します。

---

## 頂点シェーダー（Vertex Shader）

---

ここで扱うメッシュは、**頂点（Vertex）**と、それらをつなぐ三角形の面でできています。Wireframe では面の**辺（Edge）**が見えます。
頂点シェーダーは、この**頂点1つ1つの位置を動かして、形を変えます。**

Scene ビュー左上の描画モードを **Wireframe** に切り替えて、頂点と辺を見てください。

![WireFrame モードでの表示](images/wireframe-mode.png)

> 頂点が少ないモデル（ローポリ）は、頂点シェーダーで動かしてもカクカクにしか曲がりません。
> 頂点シェーダーで形を変えるなら、**動かしたい細かさに見合った頂点数**が要ります。
> `ShaderBasics_Sample` の `UVChecker`（Quad、頂点4つ）と、`WavePlane` グループの `Plane`（頂点121個）を Wireframe で見比べてください。

!!! note "画像準備中：Quad と Plane の頂点数"
    `UVChecker`（Quad）と `WavePlane` の `Plane` を Wireframe で並べた比較を載せます。予定画像：`images/shader-wireframe-quad-plane.png`。

---

## 頂点シェーダーで球をふくらませる { #vertex-sample }

---

`ShaderBasics_Work` を開き、`Sphere` が**時間に合わせてふくらんだり縮んだり**する Shader を一緒に作ります。

考え方は「**それぞれの頂点を、外側（法線の向き）へ押し出す**」です。
押し出す量を時間で変えれば、ふくらんだり縮んだりします。

```mermaid
flowchart LR
    T["Time<br>Sine Time"] --> A["Absolute<br>マイナスを消す"]
    A --> M1["Multiply<br>× Amplitude"]
    M1 --> M2["Multiply<br>× Normal Vector"]
    N["Normal Vector<br>外側の向き"] --> M2
    P["Position<br>元の頂点の位置"] --> Add["Add"]
    M2 --> Add
    Add --> V["Vertex の Position"]
```

時間で行き来する値をマイナスにならないようにし、Amplitude（押し出す量）を掛けます。それに法線の向きを掛けると「どちらへ、どれだけ動かすか」になり、元の頂点の位置に足すと新しい位置になります。最後に Vertex の Position へつなぎます。

| ノード | 役割 |
| --- | --- |
| **Position** | 元の頂点の位置 |
| **Normal Vector** | 頂点の外側の向き（法線） |
| **Time**（Sine Time） | 時間とともに -1〜1 を行き来する値 |
| **Absolute** | マイナスを消す（縮みすぎて裏返らないように） |
| **Multiply** | 押し出す量 × 向き |
| **Add** | 元の位置に、押し出す分を足す |

### 手順

---

1. `ShaderBasics` フォルダに Lit Shader Graph を作り、Open Shader Editor で開く。
2. Blackboard の **＋** から **Float** のプロパティを作り、名前を `Amplitude` にする。Default を `0.2` 程度にする。
3. 上の図のとおりにノードを置いてつなぎ、Add の出力を **Vertex の Position** につなぐ。Position と Normal Vector の **Space** は、どちらも **Object** にそろえる。
4. **Save Asset** を押す。
5. Shader Graph から Material を作り、`Sphere` にドラッグする。
6. Play せずに Scene ビューで、球がふくらんだり縮んだりすることを確かめる。Material の `Amplitude` を変えて、動く量が変わることも確かめる。

Scene ビューで動かないときは、Scene ビュー上部の効果の表示メニューで **Always Refresh** をオンにします。

> `Amplitude` は「振れ幅」という意味で、ここでは**押し出す量**です。速さではありません。
> 速さを変えたいときは、Time の値に倍率を掛けてから Sine ノードへ渡します。

> 見本：`SampleVertexShader.shadergraph`（`VertexSphere` の `InflateSphere`）

!!! note "画像準備中：球をふくらませる Shader Graph"
    `SampleVertexShader` の編集ウィンドウ全体（Blackboard の `Amplitude` と、Vertex の Position までのつながり）を載せます。予定画像：`images/shader-inflate-graph.png`。

### 頂点を動かしても変わらないもの

---

頂点シェーダーで変わるのは**見た目だけ**です。CPU 側にある Collider の形はそのままなので、ふくらんだ球に当たり判定は付いてきません。
また、元の大きさの範囲（Bounds）から大きくはみ出すように動かすと、カメラの外にあると判断されて、急に消えて見えることがあります。

### 見本：板を波打たせる { #wave-plane }

---

`ShaderBasics_Sample` の `WavePlane` グループにある `Plane` を見てください。球と同じく「頂点を法線の向きへ押し出す」Shader ですが、板全体が同じだけ動くのではなく、波が横へ進んでいきます。

違いは、押し出す量のもとになる値です。球では Time ノードの Sine Time（時間だけで決まる -1〜1 の値）を使っていましたが、板では**頂点の X 座標に時間を足した値**を Sine ノードに通しています。X 座標は Position を Split ノードで分けて取り出します。こうすると、X 座標が違う頂点どうしは押し出す量がずれるので、板が波の形になります。時間が進むと、その波の形が横へずれていきます。

| プロパティ | 役割 |
| --- | --- |
| `Amplitude` | 波の高さ（押し出す量） |
| `Frequency` | 波の細かさ。X 座標に掛ける倍率で、大きいほど波の数が増える |

`SampleWaveShader.shadergraph` を開いて、球の Shader（`SampleVertexShader`）とどこが違うかを見比べてください。
`Frequency` を大きくしすぎると、頂点の間隔より波が細かくなり、波の形がくずれます。頂点数が足りないとどうなるかを、ここで確かめられます。

---

## フラグメントシェーダーで UV Scroll { #fragment }

---

フラグメントシェーダー（**ピクセルシェーダー**ともいいます）は、ラスタライズでできた画面の点1つ1つの色を計算します。
テクスチャを貼る、色を混ぜる、光の明るさを計算する、といった処理はここで行います。

ここでは、テクスチャの表示位置をずらし続ける **UV Scroll** を作ります。流れる水や、ベルトコンベア、スクロールする背景などに使う表現です。

### UV 座標 { #uv }

---

テクスチャのどこを、モデルのどこに貼るかは **UV 座標**で決まっています。
UV はテクスチャの左下を (0, 0)、右上を (1, 1) とした座標です。モデルの頂点1つ1つが、自分の UV を持っています。

`ShaderBasics_Sample` の `UVChecker` には、`CustomUVChecker_byValle_4K.png` を貼っています。どこが (0, 0) かを確認してください。

!!! note "画像準備中：UV チェッカー"
    `UVChecker` を正面から見た画面に、UV の (0, 0) と (1, 1) の位置を書き込んだ図を載せます。予定画像：`images/shader-uv-checker.png`。

### Tiling And Offset ノード

---

**Tiling And Offset** ノードは、UV を**拡大縮小（Tiling）**したり、**ずらしたり（Offset）**します。
この UV を **Sample Texture 2D** ノードに渡すと、テクスチャの表示位置が変わります。

| 入力 | 結果 |
| --- | --- |
| **Tiling** を (2, 2) | テクスチャの Wrap Mode が Repeat なら、縦横2回ずつ繰り返す |
| **Offset** を (0.5, 0) | テクスチャが横に半分ずれる |

`UVChecker` の Material `SampleUVOffsetShader` は、Tiling と Offset を Material の値として出しています。Inspector で Offset の値を手で変えて、テクスチャがずれることを確かめてください。確認が終わったら Offset を (0, 0) に戻します。

### 実演：Offset に時間を渡す

---

**Offset に時間（Time）を渡すと、テクスチャが流れ続けます。** これが UV Scroll です。

`UVScroll` グループの `UVScroller` を見てください。テクスチャが横に流れ続けています。
Material `SampleUVScrollShader` の **ScrollSpeed** を変えると、流れる向きと速さが変わります。

```mermaid
flowchart LR
    T["Time<br>Time"] --> M["Multiply"]
    SP["ScrollSpeed<br>プロパティ"] --> M
    M -->|"Offset"| TO["Tiling And Offset"]
    TL["Tiling<br>プロパティ"] -->|"Tiling"| TO
    TO -->|"UV"| ST["Sample Texture 2D"]
    TX["Texture2D<br>プロパティ"] --> ST
    ST --> BC["Fragment の Base Color"]
```

Time の **Time** は、時間とともに増え続ける値です。これに ScrollSpeed を掛けた値を Offset に渡すので、UV のずれが時間とともに大きくなり、テクスチャが流れ続けます。ずらした UV で Sample Texture 2D がテクスチャの色を読み、その色を Fragment の Base Color につなぎます。

> Offset が 1 を超えても、テクスチャの Wrap Mode が Repeat なら同じ模様が繰り返されるので、途切れずに流れ続けます。

### 演習：UV Scroll を作る

---

`ShaderBasics_Work` の `Quad` に、テクスチャが流れ続ける Shader を**自分で考えて作ってください。** テクスチャには `CustomUVChecker_byValle_4K.png` を使います。

うまくいかないときは、次の順で1つずつ確かめます。

1. Sample Texture 2D の出力を **Fragment の Base Color** につないで、テクスチャが表示されるか
2. Tiling And Offset の Offset に数値を手で入れて、テクスチャがずれるか
3. その数値の代わりに Time をつないで、流れ続けるか
4. 流れる速さを Material から変えられるように、Blackboard に Vector2 のプロパティを作って Time に掛けられるか

> 見本：`SampleUVScrollShader.shadergraph`（`UVScroll` の `UVScroller`）

!!! note "画像準備中：UV Scroll の Shader Graph"
    `SampleUVScrollShader` の編集ウィンドウ全体（Time × ScrollSpeed が Tiling And Offset の Offset に入るところ）を載せます。予定画像：`images/shader-uvscroll-graph.png`。

> `UVIndex` の `SampleUVIndexShader` は、Tiling と Offset を使って**テクスチャを区画に分け、表示する区画を切り替える**ところまで作っています。
> Material の **Index** と **Divide** を変えて、何が起きるか確かめてください。

---

## 🧯 うまくいかないとき

---

| 症状 | 原因と対処 |
| --- | --- |
| Shader Graph を編集したのに**見た目が変わらない** | 編集ウィンドウ左上の **Save Asset** を押していない |
| Material が**ピンク色**になる | Shader がエラーになっている／URP 用でない Shader を使っている |
| Play していないと**時間で動かない** | Scene ビュー上部の効果の表示メニューで **Always Refresh** をオンにする |
| 頂点シェーダーで**形がカクカクにしか動かない** | 頂点数が少ない。頂点の多いモデル（Sphere・Plane）で試す |
| 球が**縮んで裏返る** | 押し出す量がマイナスになっている。Absolute などで 0 以上にする |
| 球が**ふくらまず、全体が横にずれる** | 法線ではなく決まった向きを足している。Normal Vector を掛けているか確認する |
| Blackboard に作ったプロパティが**Material に出てこない** | プロパティをノードとしてグラフに置いて、どこにもつないでいない／Save していない |
| UV Scroll で、**テクスチャの端が伸びた線になる** | テクスチャの Wrap Mode が Clamp。テクスチャの Import Settings で Repeat にする |

---

## まとめ

---

- Shader は、**GPU で行う描画処理を制御するもの**。Material 1つにつき、Shader が必ず1つ付いている
- 描画は **頂点シェーダー（形）→ ラスタライズ → フラグメントシェーダー（色）** の順に進む
- 頂点シェーダーは、頂点を法線の向きへ押し出すなどして**形を変える**。変わるのは見た目だけで、Collider は変わらない
- フラグメントシェーダーは、UV でテクスチャの色を読み、**点ごとの色を決める**。Offset に時間を渡すと UV Scroll になる

次回の Shader② では、Lit の Shader の中で行われている PBR の考え方と、N と L の比較を段階に区切って塗るセルルックを、Shader Graph で作ります。

---

## 🔗 参考リンク

---

- [Shader Graph マニュアル](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/index.html)
- [Add Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Add-Node.html)
- [Tiling And Offset Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Tiling-And-Offset-Node.html)
- [Time Node](https://docs.unity3d.com/Packages/com.unity.shadergraph@17.3/manual/Time-Node.html)

---

[シラバス](../index.md) ｜ 前の単元：[Lighting](lighting.md) ｜ 次の単元：[Shader②：PBR とセルルック](pbr-toon.md)
