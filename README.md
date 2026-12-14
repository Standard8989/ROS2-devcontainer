# ROS 2 Jazzy C++ Dev Container (WSLg / Linux Desktop 両対応)

**Windows (WSL2 Mirrored + `docker-ce` + WSLg)** と **Linux Desktop** の両方で動作する ROS 2 Jazzy C++ 開発環境です。  
VS Code の Dev Containers 起動時に [`.devcontainer/setup-gui.sh`](.devcontainer/setup-gui.sh) がホスト環境を自動判別し、WSLg (`/dev/dxg` + D3D12) または Linux Desktop (`/dev/dri` + X11/Wayland) 用の設定 (`.devcontainer/compose.gui.yaml`) を自動生成します。

## 主な特徴

- **ハードウェアアクセラレーション対応 GUI (WSLg / Linux Desktop 自動切替)**:
  - ブラウザ (noVNC / Xvfb) を使わず、WSLg または Linux Desktop のディスプレイへ直接描画します。
  - **WSL2**: `/dev/dxg` + `/mnt/wslg` + Mesa D3D12 を自動選択（GPU アダプタ未固定のため **AMD / Intel どちらの PC でも**動作）。
  - **Linux Desktop**: `/dev/dri`（ホストの `video`/`render` 数値 GID を自動付与）+ X11 (`XAUTHORITY` / `xhost`) / Wayland を自動設定（`nvidia-container-toolkit` 導入済み環境では NVIDIA GPU も自動検出）。
  - `rviz2`、`rqt_graph`、Gazebo Harmonic (`ros-jazzy-ros-gz`) が利用可能です。
- **ホスト PC / WSL2 と同一のネットワーク (`network_mode: host`)**:
  - WSL2 の `Mirrored` モードと WSL2 内 `docker-ce` を組み合わせることで、コンテナ内から物理 LAN / Wi-Fi と同じネットワークに直接接続でき、マイコンとの生 UDP 通信をプロキシなしで扱えます。
- **UDP ポート・ROS 2 設定を `.devcontainer/.env` で簡単管理**:
  - マイコン通信用ポート (`MCU_UDP_PORT`, `ROS_UDP_PORT`) や `ROS_DOMAIN_ID`, `ROS_AUTOMATIC_DISCOVERY_RANGE` を `.devcontainer/.env` から簡単に書き換えられます。
- **ネットワークデバッグ (`netshoot` + ROS 側最小コマンド)**:
  - `nicolaka/netshoot` を普段は起動せず、必要な時だけコマンドで起動できます。
  - ROS コンテナ内にも `ip`, `ss`, `ping`, `nc`, `curl`, `dig`, `traceroute` を同梱しています。
- **`ubuntu` ユーザーでの `sudo` 利用可 & シェル補完強化**:
  - ユーザー `ubuntu` のパスワードは **`pass`** に設定されています。
  - [`.devcontainer/.inputrc`](.devcontainer/.inputrc) により、Tab 1回での色付き候補表示・大文字小文字無視・`↑`/`↓` キーによる入力途中プレフィックス履歴検索などが有効になっています。

---

## 初回セットアップ手順 (Windows + WSL2 + docker-ce)

> **なぜ Windows の Docker Desktop ではなく WSL2 内に `docker-ce` を入れるのか？**
> Windows 版 Docker Desktop は内部の専用仮想マシン (`docker-desktop`) 内でコンテナを実行するため、`network_mode: host` を使っても WSL2 の `Mirrored` ネットワーク（物理 LAN の IP 等）をコンテナに直接共有できません（UDP の送信元 IP の書き換えや双方向応答の失敗、特定ローカル IP への `bind` 不可などが起きます）。
> 一方、WSL2 (`Ubuntu-24.04`) 内に直接 `docker-ce` を導入すると、Docker Desktop と共存させたまま、真の `network_mode: host` でマイコンとの生 UDP 通信を行えます。

### 1. Windows 側の設定 (`%UserProfile%\.wslconfig`)

1. Windows の `%UserProfile%\.wslconfig`（例: `C:\Users\<ユーザー名>\.wslconfig`）をメモ帳などで開き、以下のように設定します。

   ```ini
   [wsl2]
   networkingMode=mirrored
   firewall=false
   ```

2. PowerShell で WSL を最新版に更新し、一度再起動します。

   ```powershell
   wsl --update
   wsl --shutdown
   ```

3. 部室 LAN や有線/Wi-Fi 接続時の **Windows ファイアウォール**に注意してください。
   - `.wslconfig` の `firewall=false` が無効にするのは **WSL2 (Hyper-V) 側のファイアウォール**だけで、Windows 本体の **Windows Defender ファイアウォール**は引き続き有効です。
   - ROS からマイコンへの送信やその返信は通りやすい一方、**マイコン側から先に PC の固定 UDP ポート (`4001`, `4002`) へ送信してくる通信**は、許可ルールが無いと Windows 側でブロックされることがあります。
   - **管理者権限の PowerShell** で、使用する UDP ポートの受信許可ルールを追加しておいてください：
     - 部室のネットワーク プロファイルを「プライベート」に切り替えて許可する場合（推奨）：
       ```powershell
       New-NetFirewallRule -DisplayName "ROS2 MCU UDP" -Direction Inbound -Protocol UDP -LocalPort 4001,4002 -Action Allow -Profile Private
       ```
     - ネットワークが「パブリック」のまま使う場合（部室 LAN のサブネット等を `-RemoteAddress` で絞ると安全です）：
       ```powershell
       New-NetFirewallRule -DisplayName "ROS2 MCU UDP" -Direction Inbound -Protocol UDP -LocalPort 4001,4002 -RemoteAddress 192.168.1.0/24 -Action Allow -Profile Private,Public
       ```

---

### 2. WSL2 ディストリビューション (`Ubuntu-24.04`) の用意

まだ `Ubuntu-24.04` が入っていない場合は PowerShell でインストールします（すでに別の `Ubuntu` を使っていても、`Ubuntu-24.04` を分けることで Docker Desktop 環境を壊さず共存できます）。

```powershell
wsl --install -d Ubuntu-24.04
```

初回起動でユーザー名・パスワードを設定したら、WSL 内の `/etc/wsl.conf` に `systemd=true` があるか確認し、無ければ追記します。

```bash
cat /etc/wsl.conf
```

以下が含まれていれば OK です（無ければ `sudo tee -a /etc/wsl.conf` 等で追加後、`wsl --shutdown` してください）。

```ini
[boot]
systemd=true
```

---

### 3. Docker Desktop との共存設定 (Docker Desktop を入れている人のみ)

Windows 側に既に Docker Desktop をインストールしている場合は、**`Ubuntu-24.04` との競合を防ぐ設定**を行います。

1. **Docker Desktop** を開く
2. **Settings** → **Resources** → **WSL Integration** を開く
3. **`Ubuntu-24.04` のトグルを OFF** にして **Apply & restart** を押す

> これにより、他のディストリ (`Ubuntu` 等) や Windows 側ではこれまで通り Docker Desktop が使え、`Ubuntu-24.04` ではネイティブの `docker-ce` を衝突なく使えます。

---

### 4. `Ubuntu-24.04` への `docker-ce` インストール

`Ubuntu-24.04` のターミナルを開き、以下を順番に実行します。

```bash
# 1. 競合する古いパッケージがあれば削除 (存在しないパッケージ名があっても止まらないように実行)
for pkg in docker.io docker-doc docker-compose docker-compose-v2 podman-docker containerd runc; do sudo apt remove -y "$pkg" || true; done

# 2. Docker 公式 GPG 鍵と APT リポジトリの登録
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu \
  $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# 3. Docker Engine と Docker Compose プラグインのインストール
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

# 4. sudo なしで docker コマンドを実行できるようグループ追加
sudo usermod -aG docker "$USER"
```

設定反映のため、Windows PowerShell から一度 `wsl --shutdown` して `Ubuntu-24.04` を開き直し、動作確認します。

```bash
docker version
docker compose version
docker info --format '{{.Name}}'
docker run --rm --net=host alpine ip -o -f inet addr
```

`docker info --format '{{.Name}}'` が `docker-desktop` ではなく自分の PC 名（ホスト名）になっていて、`alpine` コンテナ内の `ip -o -f inet addr` に Windows / WSL2 側と同じ LAN IP が見えていれば準備完了です。

---

## 初回セットアップ手順 (Linux Desktop の場合)

1. ホスト Linux に公式 `docker-ce` と `docker-compose-plugin` をインストールし、一般ユーザーを `docker` グループへ追加します (`sudo usermod -aG docker "$USER"` のあと再ログイン)。
2. AMD / Intel GPU 搭載機であれば追加の GPU ランタイム設定は不要です。
   - NVIDIA GPU 搭載機でコンテナ内の 3D アクセラレーションを使う場合は、事前にホスト側へ `nvidia-container-toolkit` をインストールし、`sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker` を実行しておいてください（未導入でも CPU/標準構成で起動はできます）。
3. VS Code に拡張機能 **Dev Containers** (`ms-vscode-remote.remote-containers`) をインストールし、クローンしたリポジトリを開いて **Dev Containers: Reopen in Container** を実行します。

---

## Dev Container の起動方法 (WSL2 / Linux 共通)

1. VS Code に拡張機能 **Dev Containers** (`ms-vscode-remote.remote-containers`) をインストールします（Windows + WSL2 の場合は **WSL** (`ms-vscode-remote.remote-wsl`) もインストール）。
2. リポジトリを配置します。
   - **WSL2 の場合**: `Ubuntu-24.04` のターミナルで WSL 側のディレクトリ（例: `~/ros-devcon`）へ配置（`/mnt/c/...` よりビルド速度と権限面で安定します）。
   - **Linux Desktop の場合**: お好みのディレクトリへ配置。
3. リポジトリのディレクトリで VS Code を開きます。

   ```bash
   code .
   ```

4. VS Code で（WSL2 なら `Ubuntu-24.04` 接続状態を確認して）左下の `><` ボタン（または `Ctrl+Shift+P`）から **Dev Containers: Reopen in Container** を実行します。
   - 起動前に `.devcontainer/setup-gui.sh` が自動実行され、環境に応じた `.devcontainer/compose.gui.yaml` が生成されます。
5. 初回はイメージのビルドが走るため数分かかります。完了後、コンテナ内のユーザー `ubuntu` としてターミナルが開きます（`sudo` パスワード: **`pass`**）。

> **CLI から直接 `ros2` コンテナを起動したい場合**:
> ```bash
> bash .devcontainer/setup-gui.sh
> docker compose -f .devcontainer/compose.yaml -f .devcontainer/compose.gui.yaml up -d
> ```

---

## 日常の使い方

### 1. ハードウェアアクセラレーション & GUI ツールの確認

コンテナ内のターミナルで以下を実行し、GPU アクセラレーションが有効か確認します。

```bash
glxinfo -B
```

`Accelerated: yes` かつ、WSL2 では `Device: D3D12 (AMD Radeon ...)` / `D3D12 (Intel ...)`、Linux Desktop では利用中の GPU 名が表示されていれば成功です（`llvmpipe` の場合はソフトウェア描画になっています）。

各種 GUI ツールはそのまま起動してホスト側のデスクトップに表示されます。

```bash
rqt_graph
rviz2
gz sim
```

> **WSL2 のハイブリッド GPU (例: Intel 内蔵 + NVIDIA/AMD 外部 GPU) で使いたい GPU を固定したい場合**:
> `.devcontainer/.env` 内の `# MESA_D3D12_DEFAULT_ADAPTER_NAME=AMD` のコメントを外して `AMD` / `Intel` / `NVIDIA` を指定し、コンテナを再作成してください。

---

### 2. マイコン通信用 UDP ポートの変更

[`.devcontainer/.env`](.devcontainer/.env) を編集してポート番号を変更できます。

```dotenv
MCU_UDP_PORT=4001
ROS_UDP_PORT=4002
```

変更後、VS Code で **Dev Containers: Rebuild Container** を実行するか、ターミナルから `bash .devcontainer/setup-gui.sh && docker compose -f .devcontainer/compose.yaml -f .devcontainer/compose.gui.yaml up -d` で再起動すると環境変数として反映されます。

- C++ での参照例: `std::getenv("MCU_UDP_PORT")`
- Python での参照例: `os.getenv("MCU_UDP_PORT")`
- 受信待ち受け (`bind`) は特別な理由がない限り `0.0.0.0` (`INADDR_ANY`) にしておくと、PC の IP が変わってもそのまま受信できて安定します。

---

### 3. `netshoot` によるネットワークデバッグ

`netshoot` は通常起動せず、デバッグしたい時だけ WSL (`Ubuntu-24.04`) 側のターミナルから起動します。`network_mode: host` のため、ROS コンテナと同じネットワーク空間のパケット・ポートをそのまま監視できます。

```bash
# 対話シェル (zsh) で起動し、終了したら自動削除
docker compose -f .devcontainer/compose.yaml --profile debug run --rm netshoot
```

よく使うコマンド例（`netshoot` 内、または単発実行）：

```bash
# 待ち受け中の UDP ポート一覧を確認
ss -ulpn

# 指定ポート (4001 / 4002) の UDP パケットをキャプチャ
tcpdump -i any -nn -vv "udp and (port 4001 or port 4002)"

# 1コマンドだけ直接実行して抜ける例
docker compose -f .devcontainer/compose.yaml --profile debug run --rm netshoot tcpdump -i any -nn "udp and (port 4001 or port 4002)"
```

ROS コンテナ側でも最低限のネットワークコマンドが使えます：

- `ip addr`, `ip route`, `ss -ulpn`
- `ping <マイコンIP>`
- `nc -u -l 4001` (UDP 受信テスト), `nc -u <IP> 4002` (UDP 送信テスト)
- `curl`, `dig`, `traceroute`

---

### 4. C++ 開発 (フォーマット & IntelliSense)

- **自動フォーマット (`.clang-format`)**:
  - [`.vscode/settings.json`](.vscode/settings.json) により、C / C++ ファイルの保存時にプロジェクト直下の [`.clang-format`](.clang-format) に従って自動整形されます（コンテナ内に `clang-format` も同梱済み）。
- **C++ IntelliSense 精度向上 (`compile_commands.json`)**:
  - コンテナ内の `~/.colcon/defaults.yaml` により、`colcon build` 実行時に自動で `-DCMAKE_EXPORT_COMPILE_COMMANDS=ON` が付与されます。
  - VS Code で `Ctrl+Shift+B`（ビルドタスク `colcon build (with compile_commands.json)`）を実行すると、`ros2_ws` のビルドと合わせて `ros2_ws/build/compile_commands.json` が自動統合され、C/C++ 拡張機能の補完・定義ジャンプが有効になります。
- **Eigen3 (`libeigen3-dev` / `ros-jazzy-eigen3-cmake-module`)**:
  - コンテナ内に Eigen3 を同梱済みで、`#include <Eigen/Dense>` の補完パスも設定済みです。
  - `CMakeLists.txt` では `find_package(eigen3_cmake_module REQUIRED)` と `find_package(Eigen3 REQUIRED)` のあと `target_link_libraries(ターゲット名 Eigen3::Eigen)`（または `ament_target_dependencies` に `Eigen3`）でリンクできます。
- **SICK LiDAR ドライバ (`ros-jazzy-sick-scan-xd`)**:
  - コンテナ内に `sick_scan_xd` を同梱済みです。`network_mode: host` 構成のため、実機 LiDAR との通信にもそのまま利用できます。
  - SICK TiM 5xx の初期設定が Cola-A (ASCII) の場合、既定の `use_binary_protocol=true` (Cola-B) からの自動切替時に `sick_generic_caller` がクラッシュ (`exit code -11`) することがあります。安定起動しない場合は `use_binary_protocol:=false` を指定して起動してください（または SOPAS ET で LiDAR 側を Cola-B にして保存）。
    ```bash
    ros2 launch sick_scan_xd sick_tim_5xx.launch.py hostname:=192.168.21.2 use_binary_protocol:=false
    ```
  - RViz2 で点群を表示するときは、`Global Options` → `Fixed Frame` を **`map`** または **`cloud`** にし、`Add` → `By topic` から **`/cloud`** (`PointCloud2`) や **`/scan`** (`LaserScan`) を追加してください。

---

## トラブルシューティング

- **`sudo` ができない / パスワードを聞かれる**:
  - パスワードは `pass` です。
- **`glxinfo -B` が `llvmpipe` になる / GPU が効かない**:
  - **WSL2 の場合**: Windows 側の GPU ドライバを最新化し、`wsl --update` 後に `wsl --shutdown` して WSL を再起動してください。WSL ホスト側で `ls -la /dev/dxg` と `/usr/lib/wsl/lib` が存在するか確認してください。
  - **Linux Desktop の場合**: ホストに `/dev/dri` が存在するか確認してください（NVIDIA GPU 利用時は `nvidia-container-toolkit` の導入と Docker の再起動が必要です）。
- **Linux Desktop で GUI アプリが `Can't open display` になる**:
  - ホスト側ターミナルで `xhost +local:` を実行してから、コンテナを起動（または `Reopen in Container`）し直してください。
- **UDP パケットが Windows まで来ているのにコンテナで受け取れない / `docker compose` で権限エラーが出る**:
  - `docker info --format '{{.Name}}'` を実行し、`docker-desktop` になっていないか確認してください。Docker Desktop の WSL Integration を OFF にしたあとも `/usr/local/lib/docker/cli-plugins` に古いシンボリックリンクが残って権限エラーが出る場合は、以下を実行してからリビルドしてください：
    ```bash
    sudo systemctl restart docker.socket docker.service
    sudo find /usr/local/lib/docker/cli-plugins -type l -lname '/mnt/wsl/docker-desktop/*' -delete
    docker info --format '{{.Name}}'
    ```
  - Windows 側の Wireshark では見えるのに `netshoot` の `tcpdump` に届かない場合、Windows Defender ファイアウォールでブロックされている可能性が高いです。「Windows 側の設定」の `New-NetFirewallRule` で `4001,4002` が許可されているか、ネットワーク プロファイルが「パブリック」になっていないか確認してください。
  - プログラム側が存在しない IP に `bind` していないか確認し、`ss -ulpn` で該当ポートが待ち受け状態にあるか確認してください。
- **ノード一覧やトピック・RViz2 から別ターミナルのノードが見えない / `ros2 topic list` 等がフリーズする（WSL2 Mirrored）**:
  - WSL2 Mirrored では `127.0.0.1` (`loopback0`) のルーティング仕様により、`ros2cli` デーモン接続のフリーズや `LOCALHOST` 範囲での FastDDS ディスカバリ失敗が起きることがあります。
  - コンテナ内には自動対策として [`.devcontainer/ros2cli_wsl_fix.py`](.devcontainer/ros2cli_wsl_fix.py) と [`.devcontainer/fastdds_wsl_mirrored.xml`](.devcontainer/fastdds_wsl_mirrored.xml)（`127.0.0.1` を除外し `lo` 上の `10.255.255.254` + SHM のみを使用、外部 LAN へは漏れません）を組み込み済みです。古いコンテナを使っている場合は **Dev Containers: Rebuild Container** を実行してください。
  - もしコンテナ外（WSL ホスト側）でも同様の `127.0.0.1` タイムアウトが出る場合は、`--no-daemon` を付けるか、`sudo ip route replace local 127.0.0.1/32 dev lo table 127` で解消できます。
