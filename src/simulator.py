import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import json

class RescueSimulator:
    def __init__(self):
        # --- 1. 初始设置 ---
        # 将无人机起始点设置在“蓝色指挥帐篷”位置 (-15, -15, 0)
        self.drone_pos = np.array([-15.0, -15.0, 0.0])
        self.path = [self.drone_pos.copy()]
        
        # --- 2. 灾后救援场景配置 (环境库) ---
        self.buildings = [
            # 1. 倒塌的废墟 (障碍物) - 位于中心，阻挡直线路径
            {'x': -5, 'y': -5, 'h': 4, 'w': 15, 'd': 15, 'color': 'gray', 'name': '中心废墟(4m)'},
            
            # 2. 幸存者所在的屋顶 (目标点) - 位于右上角
            {'x': 15, 'y': 15, 'h': 10, 'w': 6, 'd': 6, 'color': 'red', 'name': '受困楼房(10m)'},
            
            # 3. 临时救援帐篷 (起降点) - 位于左下角，无人机出生点
            {'x': -15, 'y': -15, 'h': 3, 'w': 5, 'd': 5, 'color': 'blue', 'name': '指挥帐篷(3m)'},
            
            # 4. 危险的高压线塔 (禁飞区) - 位于左上方，极高
            {'x': -15, 'y': 10, 'h': 30, 'w': 2, 'd': 2, 'color': 'orange', 'name': '受损电塔(30m)'},
        ]

    def execute_command(self, json_output):
        """
        解析 LLM 输出的 JSON 并更新无人机位置
        """
        print(f"👻 正在执行指令解析...")
        try:
            # 兼容处理：有时 LLM 输出会包含 Markdown 代码块标记，去掉它
            clean_json = json_output.replace("```json", "").replace("```", "").strip()
            actions = json.loads(clean_json)
            
            for act in actions:
                cmd_type = act.get('action')
                
                if cmd_type == 'move':
                    distance = float(act.get('distance', 0))
                    direction = act.get('direction', 'forward')
                    
                    # 简单的坐标变换 (假设无人机始终面朝 Y 轴正方向，简化演示)
                    if direction == 'up': self.drone_pos[2] += distance
                    elif direction == 'down': self.drone_pos[2] -= distance
                    elif direction == 'left': self.drone_pos[0] -= distance
                    elif direction == 'right': self.drone_pos[0] += distance
                    elif direction == 'forward': self.drone_pos[1] += distance
                    elif direction == 'back': self.drone_pos[1] -= distance
                    
                    # 记录新位置
                    self.path.append(self.drone_pos.copy())
                    print(f" -> 动作: 移动 {direction} {distance}m | 当前坐标: {self.drone_pos}")
                
                elif cmd_type == 'device':
                    print(f" -> 设备: {act['component']} 状态: {act['state']}")
                
                elif cmd_type == 'hover':
                    print(f" -> 悬停: {act['duration']} 秒")

        except Exception as e:
            print(f"❌ 解析错误: {e}")
            print(f"原始数据: {json_output}")

    def draw_box(self, ax, b):
        """画一个长方体代表障碍物"""
        x, y, z = b['x'], b['y'], 0
        dx, dy, dz = b['w'], b['d'], b['h']
        
        xx = [x, x+dx, x+dx, x, x]
        yy = [y, y, y+dy, y+dy, y]
        
        # 增加透明度 alpha=0.5 方便看到后面的轨迹
        kwargs = {'alpha': 0.5, 'color': b['color'], 'linewidths': 0.5, 'edgecolors': 'black'}
        
        # 侧面
        ax.add_collection3d(Poly3DCollection([list(zip(xx, yy, [0]*5))], **kwargs))
        ax.add_collection3d(Poly3DCollection([list(zip(xx, yy, [dz]*5))], **kwargs))
        
        # 立面
        ax.add_collection3d(Poly3DCollection([list(zip([x, x+dx, x+dx, x], [y, y, y, y], [0, 0, dz, dz]))], **kwargs))
        ax.add_collection3d(Poly3DCollection([list(zip([x, x+dx, x+dx, x], [y+dy, y+dy, y+dy, y+dy], [0, 0, dz, dz]))], **kwargs))
        ax.add_collection3d(Poly3DCollection([list(zip([x, x, x, x], [y, y+dy, y+dy, y], [0, 0, dz, dz]))], **kwargs))
        ax.add_collection3d(Poly3DCollection([list(zip([x+dx, x+dx, x+dx, x+dx], [y, y+dy, y+dy, y], [0, 0, dz, dz]))], **kwargs))

    def visualize(self):
        fig = plt.figure(figsize=(10, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        # 1. 画环境
        for b in self.buildings:
            self.draw_box(ax, b)
            # 文字标签上浮 2米，防止被楼遮住
            ax.text(b['x'], b['y'], b['h'] + 2, b['name'], fontsize=9, fontweight='bold')

        # 2. 画轨迹
        path = np.array(self.path)
        ax.plot(path[:,0], path[:,1], path[:,2], label='Rescue Path', color='green', linewidth=2, linestyle='--')
        
        # 标记起点 (Blue Tent) 和终点 (Current Pos)
        ax.scatter(path[0,0], path[0,1], path[0,2], color='blue', s=100, label='Start (Base)')
        ax.scatter(path[-1,0], path[-1,1], path[-1,2], color='red', marker='*', s=150, label='Drone')

        # --- 3. 关键：设置整体长宽高视野 ---
        # X/Y 轴：-25 到 25 (总宽 50米)，留出边缘空隙
        ax.set_xlim(-25, 25)
        ax.set_ylim(-25, 25)
        # Z 轴：0 到 40 (总高 40米)，必须要高于最高的电塔(30m)
        ax.set_zlim(0, 40)
        
        ax.set_xlabel('X (East/West)')
        ax.set_ylabel('Y (North/South)')
        ax.set_zlabel('Z (Height)')
        ax.legend()
        plt.title("Scenario: Disaster Search & Rescue (Scheme 1)")
        plt.show()

# --- 测试代码 (模拟一段完整的救援任务) ---
if __name__ == "__main__":
    # 模拟 LLM 输出的指令：
    # 任务：从帐篷起飞 -> 飞越中心废墟(高4m) -> 到达受困楼房(高10m) -> 投放物资(悬停)
    dummy_llm_output = '''
    [
        {"action": "move", "direction": "up", "distance": 15},
        {"action": "device", "component": "camera", "state": "on"},
        {"action": "move", "direction": "right", "distance": 15},
        {"action": "move", "direction": "forward", "distance": 30},
        {"action": "move", "direction": "down", "distance": 5},
        {"action": "hover", "duration": 10},
        {"action": "device", "component": "loudspeaker", "state": "on"}
    ]
    '''
    
    sim = RescueSimulator()
    sim.execute_command(dummy_llm_output)
    sim.visualize()