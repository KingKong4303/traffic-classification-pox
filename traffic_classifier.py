from pox.core import core
import pox.openflow.libopenflow_01 as of
import time

log = core.getLogger()

# Counters
tcp_count = 0
udp_count = 0
icmp_count = 0

# Time tracking
start_time = time.time()

class TrafficClassifier(object):
    def __init__(self, connection):
        self.connection = connection
        connection.addListeners(self)

    def _handle_PacketIn(self, event):
        global tcp_count, udp_count, icmp_count, start_time

        packet = event.parsed
        if not packet.parsed:
            return

        ip_packet = packet.find('ipv4')

        if ip_packet:
            if ip_packet.find('tcp'):
                tcp_count += 1
            elif ip_packet.find('udp'):
                udp_count += 1
            elif ip_packet.find('icmp'):
                icmp_count += 1

            total = tcp_count + udp_count + icmp_count

            # Print stats every 10 packets
            if total % 2 == 0 and total > 0:
                elapsed = time.time() - start_time
                rate = total / elapsed if elapsed > 0 else 0

                # Protocol dominance
                if tcp_count > udp_count and tcp_count > icmp_count:
                    dominant = "TCP"
                elif udp_count > icmp_count:
                    dominant = "UDP"
                else:
                    dominant = "ICMP"

                log.info("===== TRAFFIC STATS =====")
                log.info("Total Packets: %s", total)
                log.info("TCP: %s (%.2f%%)", tcp_count, (tcp_count/total)*100)
                log.info("UDP: %s (%.2f%%)", udp_count, (udp_count/total)*100)
                log.info("ICMP: %s (%.2f%%)", icmp_count, (icmp_count/total)*100)
                log.info("Packets/sec: %.2f", rate)
                log.info("Dominant Protocol: %s", dominant)
                log.info("=========================")

                # ✅ ADD THIS (file logging for graphs)
                with open("traffic_stats.txt", "a") as f:
                    f.write(f"{tcp_count},{udp_count},{icmp_count}\n")


def launch():
    def start_switch(event):
        log.info("Traffic Classifier Running")
        TrafficClassifier(event.connection)

    core.openflow.addListenerByName("ConnectionUp", start_switch)
