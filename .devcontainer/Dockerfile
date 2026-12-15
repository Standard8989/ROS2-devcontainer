FROM osrf/ros:jazzy-desktop

ENV DEBIAN_FRONTEND=noninteractive

# C++ / ROS 2 開発ツール + Gazebo Harmonic (ros-gz) + 最低限のネットワークコマンド
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    clang-format \
    gdb \
    git \
    sudo \
    libeigen3-dev \
    libasio-dev \
    python3-colcon-common-extensions \
    ros-jazzy-demo-nodes-cpp \
    ros-jazzy-rqt-graph \
    ros-jazzy-ros-gz \
    ros-jazzy-eigen3-cmake-module \
    ros-jazzy-sick-scan-xd \
    iproute2 \
    iputils-ping \
    netcat-openbsd \
    curl \
    dnsutils \
    traceroute \
    && rm -rf /var/lib/apt/lists/*

# WSLg GUI 描画 & Mesa D3D12 ハードウェアアクセラレーション用パッケージ (AMD / Intel 両対応)
RUN apt-get update && apt-get install -y --no-install-recommends \
    mesa-utils \
    mesa-vulkan-drivers \
    vulkan-tools \
    libgl1 \
    libglx-mesa0 \
    libgl1-mesa-dri \
    libegl1 \
    libegl-mesa0 \
    qtwayland5 \
    libwayland-client0 \
    libwayland-egl1 \
    libwayland-cursor0 \
    libxcb-cursor0 \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# /usr/lib/wsl/lib を動的リンカへ登録 (sudo 実行時や setup.bash 読み込み後も libd3d12 / libdxcore を解決可能にする)
RUN echo "/usr/lib/wsl/lib" > /etc/ld.so.conf.d/wsl.conf && ldconfig

# ubuntu ユーザー設定 (sudo 用パスワード: pass、GPU/レンダーデバイス用グループ追加)
RUN if ! id -u ubuntu >/dev/null 2>&1; then \
      useradd --create-home --uid 1000 --user-group --shell /bin/bash ubuntu; \
    fi \
    && usermod -aG sudo,video ubuntu \
    && (getent group render >/dev/null 2>&1 && usermod -aG render ubuntu || true) \
    && echo "ubuntu:pass" | chpasswd \
    && if ! grep -qxF "source /opt/ros/jazzy/setup.bash" /home/ubuntu/.bashrc; then \
         printf '\nsource /opt/ros/jazzy/setup.bash\n' >> /home/ubuntu/.bashrc; \
       fi \
    && chown ubuntu:ubuntu /home/ubuntu/.bashrc

# 使いやすい bash / Readline 設定 (.inputrc) と colcon 既定設定を配置
COPY --chown=ubuntu:ubuntu --chmod=0644 .inputrc /home/ubuntu/.inputrc
RUN install -d -o ubuntu -g ubuntu /home/ubuntu/.colcon
COPY --chown=ubuntu:ubuntu --chmod=0644 colcon-defaults.yaml /home/ubuntu/.colcon/defaults.yaml

# WSL2 Mirrored 環境の loopback0 による ros2cli デーモン接続ハング対策
COPY --chmod=0644 ros2cli_wsl_fix.py /usr/local/lib/python3.12/dist-packages/ros2cli_wsl_fix.py
RUN printf '\ntry:\n    import ros2cli_wsl_fix\nexcept Exception:\n    pass\n' >> /usr/lib/python3.12/sitecustomize.py

# WSL2 Mirrored 環境用の FastDDS プロファイル (127.0.0.1 を除外し lo の 10.255.255.254 + SHM を使用)
RUN install -d -o root -g root /etc/ros2
COPY --chmod=0644 fastdds_wsl_mirrored.xml /etc/ros2/fastdds_wsl_mirrored.xml

# 共通既定環境変数 (WSLg / Linux 固有の GPU・ディスプレイ設定は compose.gui.yaml 側で付与)
ENV QT_X11_NO_MITSHM=1 \
    QT_QPA_PLATFORM=xcb \
    ROS_DOMAIN_ID=0 \
    ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST

USER ubuntu
WORKDIR /workspaces/ros2-cpp-dev
