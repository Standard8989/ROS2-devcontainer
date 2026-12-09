"""Workaround for WSL2 Mirrored loopback0 TCP RST mismatch stalling ros2cli."""

import errno
import os
import socket
import sys


def _patch_ros2cli():
    """Prevent multi-minute TCP connect stalls when checking ros2 daemon status."""
    if not sys.argv or os.path.basename(sys.argv[0]) != "ros2":
        return
    try:
        import ros2cli.daemon as daemon
        import ros2cli.node.daemon as node_daemon
    except Exception:
        return

    orig_connected = node_daemon.DaemonNode.connected.fget

    def safe_connected(self):
        addr = daemon.get_address()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(addr)
            return False
        except OSError as exc:
            if exc.errno != errno.EADDRINUSE:
                return False
        finally:
            sock.close()

        prev_timeout = socket.getdefaulttimeout()
        socket.setdefaulttimeout(0.25)
        try:
            return orig_connected(self)
        except (TimeoutError, OSError):
            return False
        finally:
            socket.setdefaulttimeout(prev_timeout)

    node_daemon.DaemonNode.connected = property(safe_connected)


_patch_ros2cli()
