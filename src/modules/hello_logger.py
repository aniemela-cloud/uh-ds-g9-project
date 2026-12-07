import logging
from pathlib import Path
from typing import Optional, Union

from modules.message import HelloMessage


class HelloLogger:
    def __init__(self, log_file: Optional[Union[str, Path]] = None):
        """Create a logger that writes to the given path or the default log."""
        default_log_file = Path(__file__).resolve().parents[2] / "logs" / "hello.log"
        self._log_file = Path(log_file) if log_file is not None else default_log_file
        self._logger = logging.getLogger(f"{__name__}.{self._log_file.resolve()}")
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False

    def _ensure_file_handler(self) -> None:
        """Add a timestamped file handler once for this log path."""
        log_file = str(self._log_file.resolve())
        if any(
            getattr(handler, "_hello_log_file", None) == log_file
            for handler in self._logger.handlers
        ):
            return

        self._log_file.parent.mkdir(parents=True, exist_ok=True)
        handler = logging.FileHandler(self._log_file, encoding="utf-8")
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(message)s",
                datefmt="%Y-%m-%dT%H:%M:%S%z",
            )
        )
        handler._hello_log_file = log_file
        self._logger.addHandler(handler)

    def log_received_hello(
        self,
        interface_address: str,
        interface_port: Optional[int],
        sender_address: tuple[str, int],
        message: HelloMessage,
    ) -> None:
        """Record a received Hello packet and both local and remote endpoints."""
        self._ensure_file_handler()
        self._logger.info(
            "Received Hello on interface %s:%s from %s:%s "
            "router_id=%s area_id=%s "
            "network_mask=%s hello_interval=%s dead_interval=%s "
            "priority=%s designated_router=%s backup_designated_router=%s "
            "neighbors=%s",
            interface_address,
            interface_port,
            sender_address[0],
            sender_address[1],
            message.router_id,
            message.area_id,
            message.network_mask,
            message.hello_interval,
            message.router_dead_interval,
            message.router_priority,
            message.designated_router,
            message.backup_designated_router,
            ",".join(map(str, message.neighbors)) or "-",
        )

    def log_ignored_hello(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        router_id: str,
        mismatches: list[str],
    ) -> None:
        """Record why a decoded Hello packet was ignored."""
        self._ensure_file_handler()
        self._logger.warning(
            "Ignored Hello on interface %s (%s:%s) router_id=%s mismatches=%s",
            interface_id,
            interface_address,
            interface_port,
            router_id,
            "; ".join(mismatches),
        )

    def log_sent_hello(
        self,
        interface_address: str,
        interface_port: Optional[int],
        destination_address: tuple[str, Optional[int]],
        message: HelloMessage,
    ) -> None:
        """Record a sent Hello packet and its local and remote endpoints."""
        self._ensure_file_handler()
        self._logger.info(
            "Sent Hello on interface %s:%s to %s:%s "
            "router_id=%s area_id=%s "
            "network_mask=%s hello_interval=%s dead_interval=%s "
            "priority=%s designated_router=%s backup_designated_router=%s "
            "neighbors=%s",
            interface_address,
            interface_port,
            destination_address[0],
            destination_address[1],
            message.router_id,
            message.area_id,
            message.network_mask,
            message.hello_interval,
            message.router_dead_interval,
            message.router_priority,
            message.designated_router,
            message.backup_designated_router,
            ",".join(map(str, message.neighbors)) or "-",
        )

    def log_send_failure(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        destination_address: tuple[str, Optional[int]],
        error: OSError,
    ) -> None:
        """Record a failed Hello send without hiding the socket error."""
        self._ensure_file_handler()
        self._logger.error(
            "Failed to send Hello on interface %s (%s:%s) to %s:%s error=%s",
            interface_id,
            interface_address,
            interface_port,
            destination_address[0],
            destination_address[1],
            error,
        )

    def log_receive_failure(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        stage: str,
        sender_address: Optional[tuple[str, int]],
        error: Exception,
    ) -> None:
        """Record a socket or decode failure while receiving a Hello."""
        self._ensure_file_handler()
        sender = (
            f"{sender_address[0]}:{sender_address[1]}"
            if sender_address is not None
            else "unknown"
        )
        self._logger.error(
            "Failed to receive Hello on interface %s (%s:%s) "
            "stage=%s from=%s error=%s",
            interface_id,
            interface_address,
            interface_port,
            stage,
            sender,
            error,
        )

    def log_interface_status(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        previous_state: str,
        interface_state: str,
        reason: str,
        designated_router: str,
        backup_designated_router: str,
    ) -> None:
        """Record an interface transition, its cause, endpoint, and leaders."""
        self._ensure_file_handler()
        self._logger.info(
            "Interface %s (%s:%s) state=%s->%s reason=%s "
            "designated_router=%s "
            "backup_designated_router=%s",
            interface_id,
            interface_address,
            interface_port,
            previous_state,
            interface_state,
            reason,
            designated_router,
            backup_designated_router,
        )

    def log_neighbor_created(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        neighbor_id: str,
        initial_state: str,
    ) -> None:
        """Record a newly discovered neighbor and its initial state."""
        self._ensure_file_handler()
        self._logger.info(
            "Created neighbor id=%s interface=%s (%s:%s) state=%s",
            neighbor_id,
            interface_id,
            interface_address,
            interface_port,
            initial_state,
        )

    def log_neighbor_status(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        neighbor_id: str,
        previous_state: str,
        neighbor_state: str,
        reason: str,
    ) -> None:
        """Record a neighbor state transition and why it occurred."""
        self._ensure_file_handler()
        self._logger.info(
            "Neighbor id=%s interface=%s (%s:%s) state=%s->%s reason=%s",
            neighbor_id,
            interface_id,
            interface_address,
            interface_port,
            previous_state,
            neighbor_state,
            reason,
        )

    def log_neighbor_updated(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        neighbor_id: str,
        changes: list[str],
    ) -> None:
        """Record changes to a neighbor's priority or advertised leaders."""
        self._ensure_file_handler()
        self._logger.info(
            "Updated neighbor id=%s interface=%s (%s:%s) changes=%s",
            neighbor_id,
            interface_id,
            interface_address,
            interface_port,
            "; ".join(changes),
        )

    def log_election_started(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
    ) -> None:
        """Record the start of a DR/BDR election."""
        self._ensure_file_handler()
        self._logger.info(
            "Starting DR/BDR election on interface %s (%s:%s)",
            interface_id,
            interface_address,
            interface_port,
        )

    def log_election_result(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        designated_router: str,
        backup_designated_router: str,
        interface_state: str,
    ) -> None:
        """Record the resulting DR, BDR, and interface state."""
        self._ensure_file_handler()
        self._logger.info(
            "Election result on interface %s (%s:%s) "
            "designated_router=%s backup_designated_router=%s state=%s",
            interface_id,
            interface_address,
            interface_port,
            designated_router,
            backup_designated_router,
            interface_state,
        )

    def log_election_failed(
        self,
        interface_id: int,
        interface_address: str,
        interface_port: Optional[int],
        reason: str,
    ) -> None:
        """Record why a DR/BDR election could not complete."""
        self._ensure_file_handler()
        self._logger.error(
            "Election failed on interface %s (%s:%s) reason=%s",
            interface_id,
            interface_address,
            interface_port,
            reason,
        )
