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
    
    # 绘制半圆形水平山洞（改进实现）
    if tunnels:
        tunnel_x = [t['x'] for t in tunnels]
        tunnel_y = [t['y'] for t in tunnels]
        tunnel_z = [t['z'] for t in tunnels]
        
        # 绘制隧道中心线
        ax.plot(tunnel_x, tunnel_y, tunnel_z, color='blue', linewidth=5, label='Horizontal Tunnel (Semi-circular)')
        
        # 创建半圆形隧道的3D表面
        for i in range(0, len(tunnels), 3):  # 每隔3个点绘制一次截面以提高性能
            tunnel = tunnels[i]
            # 检查点是否在地形范围内
            if (min(all_x) <= tunnel['x'] <= max(all_x) and 
                min(all_y) <= tunnel['y'] <= max(all_y)):
                
                # 绘制半圆形隧道截面（在地形上创建真实的凹陷效果）
                radius = tunnel['radius']
                u = np.linspace(0, np.pi, 20)  # 半圆
                v = np.linspace(0, 1, 10)      # 隧道长度方向
                
                # 创建半圆形隧道的表面
                U, V = np.meshgrid(u, v)
                X_semi = tunnel['x'] + radius * np.cos(U)
                Y_semi = np.full_like(U, tunnel['y'])
                Z_semi = tunnel['z'] + radius * np.sin(U)
                
                # 绘制半圆形隧道表面
                ax.plot_surface(X_semi, Y_semi, Z_semi, color='cyan', alpha=0.6)
                
                # 绘制底部水平面（可开车）
                x_bottom = np.linspace(tunnel['x'] - radius, tunnel['x'] + radius, 10)
                y_bottom = np.full_like(x_bottom, tunnel['y'])
                z_bottom = np.full_like(x_bottom, tunnel['z'])
                ax.plot(x_bottom, y_bottom, z_bottom, color='darkblue', linewidth=3)
    
    ax.set_xlabel('X Coordinate')
    ax.set_ylabel('Y Coordinate')
    ax.set_zlabel('Elevation (m)')
    ax.set_title('3D Topographic Map (with Horizontal Tunnel - Semi-circular)')
    ax.legend()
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