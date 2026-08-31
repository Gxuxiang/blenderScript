import bpy



# 指定源物体和目标物体的名称
source_obj_name = '44'
target_obj_name = '11'

# 指定想要复制的形态键的前缀
shape_key_prefix = 'a'

# 获取源物体和目标物体
source_obj = bpy.data.objects[source_obj_name]
target_obj = bpy.data.objects[target_obj_name]


# 确保源物体有形态键
if source_obj.data.shape_keys:
    # 遍历源物体的所有形态键
    for key_block in source_obj.data.shape_keys.key_blocks:
        # 检查形态键的名字是否以指定的前缀开头
        if key_block.name.startswith(shape_key_prefix):
            # 激活形态键，设置值为1
            key_block.value = 1
            # 必须更新场景，以便变化生效
            bpy.context.view_layer.update()

            # 复制源物体的形状到目标物体
            # 这里我们通过创建一个新的形态键来复制几何形状
            if key_block.name not in target_obj.data.shape_keys.key_blocks:
                target_obj.shape_key_add(name=key_block.name, from_mix=True)
            
            # 获取目标物体中对应的形态键
            target_key_block = target_obj.data.shape_keys.key_blocks[key_block.name]
            # 复制形态键的顶点数据
            for i, data_point in enumerate(key_block.data):
                target_key_block.data[i].co = data_point.co
            # 将形态键的值重置为0
            target_key_block.value = 0
            key_block.value = 0
            bpy.context.view_layer.update()