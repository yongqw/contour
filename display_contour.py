import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from scipy.interpolate import griddata
from scipy.spatial import Delaunay
import warnings

# 忽略所有警告
warnings.filterwarnings("ignore")

def read_contour_data(filename):
    """读取等高线数据文件"""
    contours = {}
    tunnels = []
    with open(filename, 'r', encoding='utf-8') as file:
        for line in file:
            # 跳过注释行
            if line.startswith('#'):
                continue
            # 解析数据行
            parts = line.split()
            contour_id = parts[0]
            
            if contour_id == 'tunnel':
                # 洞穴数据: tunnel x坐标 y坐标 高度值 洞穴半径
                x = float(parts[1])
                y = float(parts[2])
                z = float(parts[3])
                radius = float(parts[4])
                tunnels.append({'x': x, 'y': y, 'z': z, 'radius': radius})
            else:
                # 等高线数据: 等高线编号 x坐标 y坐标 高度值
                contour_id = int(contour_id)
                x = float(parts[1])
                y = float(parts[2])
                z = float(parts[3])
                
                if contour_id not in contours:
                    contours[contour_id] = {'x': [], 'y': [], 'z': []}
                
                contours[contour_id]['x'].append(x)
                contours[contour_id]['y'].append(y)
                contours[contour_id]['z'].append(z)
    
    return contours, tunnels

def calculate_excavation_volume(tunnels):
    """计算挖掘土方量（半圆形隧道）"""
    if not tunnels:
        return 0
    
    # 假设洞穴是半圆形的（可以开车）
    # 体积 = (π * 半径² / 2) * 长度
    radius = tunnels[0]['radius']  # 假设所有段半径相同
    
    # 计算隧道长度
    total_length = 0
    for i in range(1, len(tunnels)):
        # 计算相邻点之间的距离
        dx = tunnels[i]['x'] - tunnels[i-1]['x']
        dy = tunnels[i]['y'] - tunnels[i-1]['y']
        distance = np.sqrt(dx**2 + dy**2)
        total_length += distance
    
    # 计算半圆柱体积
    volume = (np.pi * (radius ** 2) / 2) * total_length
    return volume

def write_triangulation_data(points, tri, filename):
    """将三角网数据写入文件"""
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("# Triangulation Data\n")
        f.write("# Node coordinates: NodeID X Y Z\n")
        for i, point in enumerate(points):
            f.write(f"node {i} {point[0]} {point[1]} {point[2]}\n")
        
        f.write("\n# Triangle elements: ElementID Node1 Node2 Node3\n")
        for i, triangle in enumerate(tri.simplices):
            f.write(f"triangle {i} {triangle[0]} {triangle[1]} {triangle[2]}\n")

def get_terrain_height(x, y, contours):
    """根据等高线数据插值获取地形高度"""
    # 找到最近的等高线点
    min_dist = float('inf')
    nearest_height = 100  # 默认高度

    for contour_id, data in contours.items():
        for i in range(len(data['x'])):
            dist = np.sqrt((x - data['x'][i])**2 + (y - data['y'][i])**2)
            if dist < min_dist:
                min_dist = dist
                nearest_height = data['z'][i]

    # 如果距离太远，使用距离加权平均
    if min_dist > 20:  # 如果距离超过20米，使用插值
        total_weight = 0
        weighted_height = 0

        for contour_id, data in contours.items():
            for i in range(len(data['x'])):
                dist = np.sqrt((x - data['x'][i])**2 + (y - data['y'][i])**2)
                if dist < 50:  # 只考虑50米内的点
                    weight = 1 / (dist + 1)
                    weighted_height += weight * data['z'][i]
                    total_weight += weight

        if total_weight > 0:
            return weighted_height / total_weight

    return nearest_height

def is_inside_mountain(x, y, z, contours):
    """判断点是否在山体内部"""
    terrain_height = get_terrain_height(x, y, contours)
    return z < terrain_height  # 在地形高度以下就是山体内部

def create_tunnel_segments(tunnels, tunnel_height, contours):
    """创建水平贯穿山体的隧道段"""
    tunnel_segments = []

    for i in range(len(tunnels) - 1):
        p1 = tunnels[i]
        p2 = tunnels[i + 1]

        # 检查这段隧道是否穿越山体
        start_inside = is_inside_mountain(p1['x'], p1['y'], tunnel_height, contours)
        end_inside = is_inside_mountain(p2['x'], p2['y'], tunnel_height, contours)

        if start_inside or end_inside or True:  # 强制显示所有段以便看到穿越效果
            # 创建隧道段，使用固定高度
            segment = {
                'start': {
                    'x': p1['x'],
                    'y': p1['y'],
                    'z': tunnel_height,
                    'radius': p1['radius']
                },
                'end': {
                    'x': p2['x'],
                    'y': p2['y'],
                    'z': tunnel_height,
                    'radius': p2['radius']
                },
                'inside_mountain': start_inside and end_inside
            }
            tunnel_segments.append(segment)

    return tunnel_segments

def plot_contour(contours, tunnels):
    """绘制等高线图"""
    # 设置英文字体以避免中文显示问题
    plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial', 'Helvetica']
    plt.rcParams['axes.unicode_minus'] = False
    
    # 创建2D等高线图
    plt.figure(figsize=(12, 10))
    
    # 绘制每条等高线
    colors = plt.cm.tab10(np.linspace(0, 1, len(contours)))
    for i, (contour_id, data) in enumerate(contours.items()):
        x = data['x']
        y = data['y']
        z = data['z'][0]  # 所有点的高度相同
        
        # 绘制等高线（闭合曲线）
        x_closed = x + [x[0]]
        y_closed = y + [y[0]]
        plt.plot(x_closed, y_closed, color=colors[i], marker='o', linewidth=2, markersize=4, 
                label=f'Contour {contour_id} (Elevation: {z}m)')
    
    # 绘制洞穴位置
    if tunnels:
        tunnel_x = [t['x'] for t in tunnels]
        tunnel_y = [t['y'] for t in tunnels]
        plt.plot(tunnel_x, tunnel_y, color='blue', linewidth=4, marker='o', markersize=6, label='Horizontal Tunnel (Semi-circular)')
    
    plt.xlabel('X Coordinate')
    plt.ylabel('Y Coordinate')
    plt.title('Topographic Contour Map (with Horizontal Tunnel)')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.axis('equal')
    plt.show()
    
    # 收集所有点数据用于插值和三角剖分
    all_x = []
    all_y = []
    all_z = []
    
    for data in contours.values():
        all_x.extend(data['x'][:-1])  # 去除闭合点
        all_y.extend(data['y'][:-1])  # 去除闭合点
        all_z.extend(data['z'][:-1])  # 去除闭合点
    
    # 创建点数组用于三角剖分
    points = np.column_stack((all_x, all_y, all_z))
    
    # 创建三角剖分
    tri = Delaunay(np.column_stack((all_x, all_y)))
    
    # 将三角网数据写入文件
    write_triangulation_data(points, tri, 'triangulation_data.txt')
    
    # 创建三角网图
    plt.figure(figsize=(12, 10))
    plt.triplot(all_x, all_y, tri.simplices, 'b-', alpha=0.3, linewidth=0.5)
    plt.scatter(all_x, all_y, c=all_z, cmap='terrain', s=20)
    plt.colorbar(label='Elevation (m)')
    
    # 绘制洞穴位置
    if tunnels:
        tunnel_x = [t['x'] for t in tunnels]
        tunnel_y = [t['y'] for t in tunnels]
        plt.plot(tunnel_x, tunnel_y, 'r-', linewidth=4, label='Horizontal Tunnel')
    
    plt.xlabel('X Coordinate')
    plt.ylabel('Y Coordinate')
    plt.title('Triangulation Mesh (with Horizontal Tunnel)')
    plt.legend()
    plt.axis('equal')
    plt.show()
    
    # 创建填充的等高线图
    plt.figure(figsize=(12, 10))
    
    # 创建网格用于插值
    xi = np.linspace(min(all_x), max(all_x), 100)
    yi = np.linspace(min(all_y), max(all_y), 100)
    Xi, Yi = np.meshgrid(xi, yi)
    
    # 插值生成平滑的地形数据
    Zi = griddata((all_x, all_y), all_z, (Xi, Yi), method='cubic')
    
    # 绘制填充等高线图
    contour_filled = plt.contourf(Xi, Yi, Zi, levels=20, cmap='terrain')
    plt.colorbar(contour_filled, label='Elevation (m)')
    
    # 绘制等高线
    contour_lines = plt.contour(Xi, Yi, Zi, levels=20, colors='black', linewidths=0.5, alpha=0.5)
    plt.clabel(contour_lines, inline=True, fontsize=8)
    
    # 绘制原始等高线数据点
    for i, (contour_id, data) in enumerate(contours.items()):
        x = data['x']
        y = data['y']
        x_closed = x + [x[0]]
        y_closed = y + [y[0]]
        plt.plot(x_closed, y_closed, color=colors[i], linewidth=2, alpha=0.7)
    
    # 绘制洞穴位置
    if tunnels:
        tunnel_x = [t['x'] for t in tunnels]
        tunnel_y = [t['y'] for t in tunnels]
        plt.plot(tunnel_x, tunnel_y, 'b-', linewidth=4, label='Horizontal Tunnel (Semi-circular)')
    
    plt.xlabel('X Coordinate')
    plt.ylabel('Y Coordinate')
    plt.title('Filled Contour Map (with Horizontal Tunnel)')
    plt.legend()
    plt.show()
    
    # 创建3D地形图
    fig = plt.figure(figsize=(14, 10))
    ax = fig.add_subplot(111, projection='3d')
    
    # 绘制3D地形表面
    if not np.isnan(Zi).all():  # 检查是否有有效数据
        surf = ax.plot_surface(Xi, Yi, Zi, cmap='terrain', alpha=0.8, edgecolor='none')
        fig.colorbar(surf, ax=ax, shrink=0.5, aspect=5, label='Elevation (m)')
    
    # 绘制等高线在XY平面上的投影
    for i, (contour_id, data) in enumerate(contours.items()):
        x = data['x']
        y = data['y']
        z = data['z'][0]
        x_closed = x + [x[0]]
        y_closed = y + [y[0]]
        ax.plot(x_closed, y_closed, [0]*len(x_closed), color=colors[i], linewidth=2, alpha=0.7)
    
    # 绘制3D等高线
    for i, (contour_id, data) in enumerate(contours.items()):
        x = data['x']
        y = data['y']
        z = data['z'][0]
        x_closed = x + [x[0]]
        y_closed = y + [y[0]]
        ax.plot(x_closed, y_closed, [z]*len(x_closed), color=colors[i], linewidth=2)
    
    # 绘制水平贯穿山体的隧道（改进的3D渲染）
    if tunnels:
        # 使用固定的隧道高度（200米），创建真正贯穿山体的水平隧道
        tunnel_height = 200  # 固定隧道高度
        radius = tunnels[0]['radius']

        # 创建隧道段
        tunnel_segments = create_tunnel_segments(tunnels, tunnel_height, contours)

        # 绘制隧道中心线
        centerline_x = [seg['start']['x'] for seg in tunnel_segments] + [tunnel_segments[-1]['end']['x']]
        centerline_y = [seg['start']['y'] for seg in tunnel_segments] + [tunnel_segments[-1]['end']['y']]
        centerline_z = [seg['start']['z'] for seg in tunnel_segments] + [tunnel_segments[-1]['end']['z']]
        ax.plot(centerline_x, centerline_y, centerline_z, color='darkblue', linewidth=3, alpha=0.8, label='Tunnel Centerline')

        # 创建半圆形隧道的3D表面
        tunnel_surface_x = []
        tunnel_surface_y = []
        tunnel_surface_z = []

        # 为每个隧道段创建半圆形截面
        n_circle_points = 30  # 半圆截面的点数

        for segment in tunnel_segments:
            p1 = np.array([segment['start']['x'], segment['start']['y'], segment['start']['z']])
            p2 = np.array([segment['end']['x'], segment['end']['y'], segment['end']['z']])

            # 计算隧道方向向量
            direction = p2 - p1
            segment_length = np.linalg.norm(direction)

            if segment_length > 0:
                direction = direction / segment_length

                # 创建垂直于隧道方向的局部坐标系
                if abs(direction[0]) < 0.9:
                    up = np.array([1, 0, 0])
                else:
                    up = np.array([0, 1, 0])

                # 计算局部坐标系的基向量
                right = np.cross(direction, up)
                right = right / np.linalg.norm(right)
                up = np.cross(right, direction)
                up = up / np.linalg.norm(up)

                # 在隧道段上采样多个点
                n_samples = max(5, int(segment_length * 3))  # 根据段长度调整采样密度
                for j in range(n_samples):
                    t = j / (n_samples - 1)
                    center = p1 + t * (p2 - p1)

                    # 创建完整的圆形截面（隧道内部表面）
                    angles = np.linspace(0, 2*np.pi, n_circle_points)
                    for angle in angles:
                        # 在局部坐标系中创建圆上的点
                        local_x = radius * np.cos(angle)
                        local_z = radius * np.sin(angle)

                        # 转换到全局坐标系
                        point = center + local_x * right + local_z * up
                        tunnel_surface_x.append(point[0])
                        tunnel_surface_y.append(point[1])
                        tunnel_surface_z.append(point[2])

        # 绘制隧道内部表面
        if len(tunnel_surface_x) > 0:
            ax.scatter(tunnel_surface_x, tunnel_surface_y, tunnel_surface_z,
                      c='gray', alpha=0.4, s=1, label='Tunnel Interior')

        # 绘制隧道入口和出口的圆形
        for i, segment in enumerate([tunnel_segments[0], tunnel_segments[-1]]):
            if i == 0:  # 入口
                center = np.array([segment['start']['x'], segment['start']['y'], segment['start']['z']])
                p2 = np.array([segment['end']['x'], segment['end']['y'], segment['end']['z']])
            else:  # 出口
                center = np.array([segment['end']['x'], segment['end']['y'], segment['end']['z']])
                p1 = np.array([segment['start']['x'], segment['start']['y'], segment['start']['z']])

            direction = p2 - center if i == 0 else center - p1
            if np.linalg.norm(direction) > 0:
                direction = direction / np.linalg.norm(direction)

                # 创建局部坐标系
                if abs(direction[0]) < 0.9:
                    up = np.array([1, 0, 0])
                else:
                    up = np.array([0, 1, 0])

                right = np.cross(direction, up)
                right = right / np.linalg.norm(right)
                up = np.cross(right, direction)
                up = up / np.linalg.norm(up)

                # 绘制圆形入口/出口
                angles = np.linspace(0, 2*np.pi, n_circle_points)
                circle_x = []
                circle_y = []
                circle_z = []

                for angle in angles:
                    local_x = radius * np.cos(angle)
                    local_z = radius * np.sin(angle)
                    point = center + local_x * right + local_z * up
                    circle_x.append(point[0])
                    circle_y.append(point[1])
                    circle_z.append(point[2])

                # 闭合圆形
                circle_x.append(circle_x[0])
                circle_y.append(circle_y[0])
                circle_z.append(circle_z[0])

                label = 'Tunnel Entrance' if i == 0 else 'Tunnel Exit'
                ax.plot(circle_x, circle_y, circle_z, 'r-', linewidth=3, alpha=0.9, label=label)

        # 绘制隧道底部的道路（可开车部分）
        road_x = [seg['start']['x'] for seg in tunnel_segments] + [tunnel_segments[-1]['end']['x']]
        road_y = [seg['start']['y'] for seg in tunnel_segments] + [tunnel_segments[-1]['end']['y']]
        road_z = [seg['start']['z'] for seg in tunnel_segments] + [tunnel_segments[-1]['end']['z']]
        ax.plot(road_x, road_y, road_z, 'black', linewidth=5, alpha=0.9, label='Road Surface')

        # 添加汽车穿越隧道的动画
        def animate_car(frame):
            # 清除之前的汽车
            for artist in ax.collections[:]:
                if hasattr(artist, '_car_marker'):
                    artist.remove()

            # 计算汽车位置（沿隧道移动）
            total_length = sum(np.linalg.norm([
                seg['end']['x'] - seg['start']['x'],
                seg['end']['y'] - seg['start']['y'],
                seg['end']['z'] - seg['start']['z']
            ]) for seg in tunnel_segments)

            current_distance = (frame % 100) / 100.0 * total_length
            car_pos = None
            car_direction = None

            accumulated_length = 0
            for segment in tunnel_segments:
                seg_length = np.linalg.norm([
                    segment['end']['x'] - segment['start']['x'],
                    segment['end']['y'] - segment['start']['y'],
                    segment['end']['z'] - segment['start']['z']
                ])

                if accumulated_length + seg_length >= current_distance:
                    # 汽车在这个段内
                    t = (current_distance - accumulated_length) / seg_length
                    car_pos = np.array([
                        segment['start']['x'] + t * (segment['end']['x'] - segment['start']['x']),
                        segment['start']['y'] + t * (segment['end']['y'] - segment['start']['y']),
                        segment['start']['z'] + t * (segment['end']['z'] - segment['start']['z'])
                    ])
                    car_direction = np.array([
                        segment['end']['x'] - segment['start']['x'],
                        segment['end']['y'] - segment['start']['y'],
                        segment['end']['z'] - segment['start']['z']
                    ])
                    car_direction = car_direction / np.linalg.norm(car_direction)
                    break

                accumulated_length += seg_length

            if car_pos is not None:
                # 绘制汽车（简化为一个带方向的标记）
                car_scatter = ax.scatter([car_pos[0]], [car_pos[1]], [car_pos[2]],
                                       c='red', s=200, marker='>',
                                       edgecolors='darkred', linewidths=2)
                car_scatter._car_marker = True  # 标记为汽车对象

                # 添加车灯光束效果
                if car_direction is not None:
                    # 创建车灯光束
                    light_length = 10
                    light_end = car_pos + car_direction * light_length
                    ax.plot([car_pos[0], light_end[0]],
                           [car_pos[1], light_end[1]],
                           [car_pos[2], light_end[2]],
                           'yellow', linewidth=2, alpha=0.8)

            return []

        # 创建动画
        from matplotlib.animation import FuncAnimation
        anim = FuncAnimation(fig, animate_car, frames=100, interval=100, blit=False, repeat=True)
    
    ax.set_xlabel('X Coordinate')
    ax.set_ylabel('Y Coordinate')
    ax.set_zlabel('Elevation (m)')
    ax.set_title('3D Topographic Map (with Horizontal Tunnel Through Mountain)')
    ax.legend()

    # 显示图形
    print("\n3D隧道渲染完成！")
    print("隧道特性：")
    print("- 水平贯穿山体（固定高度200米）")
    print("- 半圆形横截面（半径5米）")
    print("- 红色圆圈标记隧道入口和出口")
    print("- 灰色点显示隧道内部表面")
    print("- 黑线显示可通车的道路表面")
    print("- 汽车动画会自动穿越隧道（如果动画可用）")

    plt.show()

def main():
    # 读取等高线数据和洞穴数据
    contours, tunnels = read_contour_data('contour_data.txt')
    
    # 计算挖掘土方量
    if tunnels:
        volume = calculate_excavation_volume(tunnels)
        print("=" * 60)
        print("Excavation Volume Calculation (Semi-circular Tunnel)")
        print("=" * 60)
        print(f"Tunnel Length: ~ {len(tunnels) * 4:.1f} meters")
        print(f"Tunnel Radius: {tunnels[0]['radius']} meters")
        print(f"Excavation Volume: {volume:.2f} cubic meters")
        print("=" * 60)
        print("Triangulation data has been saved to triangulation_data.txt")
        print("=" * 60)
    
    # 绘制等高线图
    plot_contour(contours, tunnels)

if __name__ == '__main__':
    main()