import bpy
import bmesh
from mathutils import Vector

def check_and_fix_degenerate_triangles(area_threshold=1e-6, dist_threshold=1e-4):
    selected_objects = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']
    if not selected_objects:
        print("请先选中至少一个网格对象。")
        return

    for obj in selected_objects:
        print(f"处理对象: {obj.name}")
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()

        # 1. 先尝试自动合并极近顶点（小于 dist_threshold）
        result = bmesh.ops.dissolve_degenerate(bm, dist=dist_threshold)
        if result:
            collapsed = len(result.get('edges_collapsed', []))
            merged = len(result.get('verts_merged', []))
            print(f"  自动清理：塌陷 {collapsed} 条边，合并 {merged} 个顶点。")

        # 2. 手动处理仍然存在的退化三角形（面积小于阈值）
        max_iter = 100  # 防止无限循环
        fixed = 0
        while max_iter > 0:
            max_iter -= 1
            # 查找退化面
            bm.faces.ensure_lookup_table()
            degenerates = [f for f in bm.faces
                           if len(f.verts) == 3 and f.calc_area() < area_threshold]
            if not degenerates:
                break

            # 只处理第一个退化面，处理完再循环检查（避免迭代器失效）
            face = degenerates[0]
            # 找到最短边
            edges = face.edges[:]
            shortest = min(edges, key=lambda e: (e.verts[0].co - e.verts[1].co).length)
            v1, v2 = shortest.verts
            # 合并到中点
            mid = (v1.co + v2.co) / 2
            try:
                bmesh.ops.pointmerge(bm, verts=[v1, v2], merge_co=mid)
                fixed += 1
            except Exception as e:
                print(f"    警告：合并顶点失败 ({e})，跳过该面。")
                # 如果失败，为了避免死循环，直接删除该面
                bmesh.ops.delete(bm, geom=[face], context='FACES')
                continue

        print(f"  手动修复了 {fixed} 个退化三角形。")

        # 3. 最后再清理一次可能产生的孤立几何
        bmesh.ops.dissolve_degenerate(bm, dist=dist_threshold)

        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

    print("所有处理完成。")

# 执行
check_and_fix_degenerate_triangles(area_threshold=0.001, dist_threshold=0.0001)