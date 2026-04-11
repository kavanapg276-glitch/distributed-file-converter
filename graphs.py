import matplotlib.pyplot as plt
import os

os.makedirs('graphs', exist_ok=True)

# ── Graph 1: Response Time vs File Size ──────────────────────
sizes = ['1KB', '10KB', '100KB', '500KB', '1MB']
times = [0.022, 0.012, 0.011, 0.038, 0.051]

plt.figure(figsize=(8, 5))
plt.plot(sizes, times, marker='o', color='blue', linewidth=2, markersize=8)
plt.title('Response Time vs File Size', fontsize=14)
plt.xlabel('File Size')
plt.ylabel('Response Time (seconds)')
plt.grid(True)
plt.tight_layout()
plt.savefig('graphs/graph1_response_time.png')
plt.close()
print("✅ Graph 1 saved: graphs/graph1_response_time.png")

# ── Graph 2: Throughput vs Concurrent Clients ─────────────────
clients    = [1, 3, 5, 10, 20]
throughput = [29.6, 163.1, 179.1, 257.6, 268.4]

plt.figure(figsize=(8, 5))
plt.plot(clients, throughput, marker='s', color='green', linewidth=2, markersize=8)
plt.title('Throughput vs Concurrent Clients', fontsize=14)
plt.xlabel('Number of Concurrent Clients')
plt.ylabel('Throughput (jobs/sec)')
plt.grid(True)
plt.tight_layout()
plt.savefig('graphs/graph2_throughput.png')
plt.close()
print("✅ Graph 2 saved: graphs/graph2_throughput.png")

# ── Graph 3: Performance vs File Size (5 clients) ────────────
sizes2 = ['1KB', '10KB', '100KB', '500KB']
times2 = [0.022, 0.020, 0.026, 0.046]

plt.figure(figsize=(8, 5))
plt.bar(sizes2, times2, color='orange', edgecolor='black')
plt.title('Performance vs File Size (5 Concurrent Clients)', fontsize=14)
plt.xlabel('File Size')
plt.ylabel('Total Time (seconds)')
plt.grid(True, axis='y')
plt.tight_layout()
plt.savefig('graphs/graph3_performance.png')
plt.close()
print("✅ Graph 3 saved: graphs/graph3_performance.png")

# ── Graph 4: Success Rate vs Clients ─────────────────────────
clients2  = [1, 3, 5, 10, 20]
success   = [100, 100, 100, 100, 100]

plt.figure(figsize=(8, 5))
plt.bar(clients2, success, color='purple', edgecolor='black', width=1.5)
plt.title('Success Rate vs Concurrent Clients', fontsize=14)
plt.xlabel('Number of Clients')
plt.ylabel('Success Rate (%)')
plt.ylim(0, 110)
plt.grid(True, axis='y')
plt.tight_layout()
plt.savefig('graphs/graph4_success_rate.png')
plt.close()
print("✅ Graph 4 saved: graphs/graph4_success_rate.png")

print("\n✅ All graphs generated in graphs/ folder!")