import bpy



selected_bones = bpy.context.selected_editable_bones

index_chains = 0



# 遍历选中的骨骼链


for i, bone in enumerate(selected_bones[0:], start=0):
    
    bone.use_connect = False

    # 设置骨骼链的最初层级（如果第一根骨骼在骨架中的层级为5，这里改为-4））

