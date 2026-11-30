package net.hydra.jojomod.mixin.access;

import net.hydra.jojomod.access.IViewArea;
import net.minecraft.client.renderer.ViewArea;
import net.minecraft.client.renderer.chunk.SectionRenderDispatcher;
import net.minecraft.core.BlockPos;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;

import javax.annotation.Nullable;

@Mixin(ViewArea.class)
public abstract class AccessViewArea implements IViewArea {
    /**There is no reason for these to be private or protected, we should be able to tap into them.*/
    @Unique
    @Override
    public SectionRenderDispatcher.RenderSection roundabout$getRenderSectionAt(BlockPos $$0){
        return getRenderSectionAt($$0);
    }


    /**Shadows, ignore
     * -------------------------------------------------------------------------------------------------------------
     * */

    @Shadow @Nullable protected abstract SectionRenderDispatcher.RenderSection getRenderSectionAt(BlockPos $$0);

}
