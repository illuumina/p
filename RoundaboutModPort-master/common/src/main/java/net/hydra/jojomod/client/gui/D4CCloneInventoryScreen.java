package net.hydra.jojomod.client.gui;

import net.hydra.jojomod.entity.D4CCloneEntity;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.animal.horse.AbstractChestedHorse;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import net.minecraft.world.entity.animal.horse.Llama;
import net.minecraft.world.entity.player.Inventory;


public class D4CCloneInventoryScreen extends AbstractContainerScreen<D4CCloneInventoryMenu> {
    private static final ResourceLocation HORSE_INVENTORY_LOCATION = ResourceLocation.parse("textures/gui/container/horse.png");
    private final D4CCloneEntity horse;
    private float xMouse;
    private float yMouse;

    public D4CCloneInventoryScreen(D4CCloneInventoryMenu p_98817_, Inventory p_98818_, D4CCloneEntity p_98819_) {
        super(p_98817_, p_98818_, p_98819_.getDisplayName());
        this.horse = p_98819_;
    }

    protected void renderBg(GuiGraphics p_282553_, float p_282998_, int p_282929_, int p_283133_) {
        int i = (this.width - this.imageWidth) / 2;
        int j = (this.height - this.imageHeight) / 2;
        p_282553_.blit(HORSE_INVENTORY_LOCATION, i, j, 0, 0, this.imageWidth, this.imageHeight);
        /*if (this.horse instanceof AbstractChestedHorse) {
            AbstractChestedHorse abstractchestedhorse = (AbstractChestedHorse)this.horse;
            if (abstractchestedhorse.hasChest()) {

            }
        }*/

        p_282553_.blit(HORSE_INVENTORY_LOCATION, i + 79, j + 17, 0, this.imageHeight, horse.getInventoryColumns() * 18, 54);

        int entityCenterY = (int)((j + 60) - 17 * this.horse.getBbHeight() / 2.0F);
        InventoryScreen.renderEntityInInventoryFollowsMouse(p_282553_, i + 51, entityCenterY, i + 51, entityCenterY, 17, 0.0F, this.xMouse, this.yMouse, this.horse);
    }

    public void render(GuiGraphics p_281697_, int p_282103_, int p_283529_, float p_283079_) {
        super.renderBackground(p_281697_, p_282103_, p_283529_, p_283079_);
        this.xMouse = (float)p_282103_;
        this.yMouse = (float)p_283529_;
        super.render(p_281697_, p_282103_, p_283529_, p_283079_);
        this.renderTooltip(p_281697_, p_282103_, p_283529_);
    }

    @Override
    public void renderBackground(GuiGraphics $$g, int $$mouseX, int $$mouseY, float $$partialTick) {
        // drawn explicitly from render()
    }
}