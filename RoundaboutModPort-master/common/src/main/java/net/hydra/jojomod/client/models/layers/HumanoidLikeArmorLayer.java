package net.hydra.jojomod.client.models.layers;

import com.google.common.collect.Maps;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.hydra.jojomod.access.IEntityAndData;
import net.hydra.jojomod.access.IPlayerEntity;
import net.hydra.jojomod.client.ClientPlatform;
import net.hydra.jojomod.client.ClientUtil;
import net.hydra.jojomod.entity.visages.JojoNPC;
import net.hydra.jojomod.client.models.visages.PlayerLikeModel;
import net.hydra.jojomod.event.index.ShapeShifts;
import net.hydra.jojomod.event.powers.StandUserClient;
import net.hydra.jojomod.event.powers.TimeStop;
import net.hydra.jojomod.item.MaskItem;
import net.hydra.jojomod.networking.ModPacketHandler;
import net.hydra.jojomod.util.config.ConfigManager;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.Model;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.Sheets;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.ModelManager;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.core.Holder;
import net.minecraft.core.component.DataComponents;
import net.minecraft.tags.ItemTags;
import net.minecraft.util.FastColor;
import net.minecraft.world.item.component.DyedItemColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.armortrim.ArmorTrim;
import org.spongepowered.asm.mixin.Unique;

import javax.annotation.Nullable;
import java.util.Map;
import java.util.Objects;

public class HumanoidLikeArmorLayer<T extends JojoNPC, M extends PlayerLikeModel<T>, A extends HumanoidModel<T>> extends RenderLayer<T, M> {
    private static final Map<String, ResourceLocation> ARMOR_LOCATION_CACHE = Maps.newHashMap();
    private final A innerModel;
    private final A outerModel;
    private final TextureAtlas armorTrimAtlas;

    @Unique
    public int roundabout$ArmorPhase;
    @Unique
    public boolean roundabout$ModifyEntity;
    @Unique
    public @org.jetbrains.annotations.Nullable ItemStack roundabout$RenderChest;
    @Unique
    public @org.jetbrains.annotations.Nullable ItemStack roundabout$RenderLegs;
    @Unique
    public @org.jetbrains.annotations.Nullable ItemStack roundabout$RenderBoots;
    @Unique
    public @org.jetbrains.annotations.Nullable ItemStack roundabout$RenderHead;

    public HumanoidLikeArmorLayer(RenderLayerParent<T, M> $$0, A $$1, A $$2, ModelManager $$3) {
        super($$0);
            this.innerModel = $$1;
            this.outerModel = $$2;
            this.armorTrimAtlas = $$3.getAtlas(Sheets.ARMOR_TRIMS_SHEET);
    }

    public void render(PoseStack $$0, MultiBufferSource $$1, int $$2, T $$3, float $$4, float $$5, float $$6, float $$7, float $$8, float $$9) {
        roundabout$ArmorPhase = 0;
        if ($$3.host != null) {
            IPlayerEntity ipe = ((IPlayerEntity) $$3.host);
            if (ShapeShifts.getShiftFromByte(ipe.roundabout$getShapeShift()) == ShapeShifts.EERIE){
                return;
            }
            StandUserClient userclient = ((StandUserClient) $$3);

            roundabout$ModifyEntity = ((TimeStop) $$3.level()).CanTimeStopEntity($$3) || ClientUtil.getScreenFreeze();
            if (roundabout$ModifyEntity) {
                if (userclient.roundabout$getRoundaboutRenderChest() == null){
                    userclient.roundabout$setRoundaboutRenderChest($$3.getItemBySlot(EquipmentSlot.CHEST).copy());
                }
                if (userclient.roundabout$getRoundaboutRenderLegs() == null){
                    userclient.roundabout$setRoundaboutRenderLegs($$3.getItemBySlot(EquipmentSlot.LEGS).copy());
                }
                if (userclient.roundabout$getRoundaboutRenderBoots() == null){
                    userclient.roundabout$setRoundaboutRenderBoots($$3.getItemBySlot(EquipmentSlot.FEET).copy());
                }
                if (userclient.roundabout$getRoundaboutRenderHead() == null){
                    userclient.roundabout$setRoundaboutRenderHead($$3.getItemBySlot(EquipmentSlot.HEAD).copy());
                }
                roundabout$RenderChest = userclient.roundabout$getRoundaboutRenderChest();
                roundabout$RenderLegs = userclient.roundabout$getRoundaboutRenderLegs();
                roundabout$RenderBoots = userclient.roundabout$getRoundaboutRenderBoots();
                roundabout$RenderHead = userclient.roundabout$getRoundaboutRenderHead();
            } else {
                if (userclient.roundabout$getRoundaboutRenderChest() != null){
                    userclient.roundabout$setRoundaboutRenderChest(null);
                }
                if (userclient.roundabout$getRoundaboutRenderLegs() != null){
                    userclient.roundabout$setRoundaboutRenderLegs(null);
                }
                if (userclient.roundabout$getRoundaboutRenderBoots() != null){
                    userclient.roundabout$setRoundaboutRenderBoots(null);
                }
                if (userclient.roundabout$getRoundaboutRenderHead() != null){
                    userclient.roundabout$setRoundaboutRenderHead(null);
                }
            }

            if (!((IPlayerEntity)$$3.host).roundabout$getMaskSlot().isEmpty()
                    && ((IPlayerEntity)$$3.host).roundabout$getMaskSlot().getItem() instanceof MaskItem ME
                    && !ME.visageData.rendersArmor()){return;
            }

        } else {
            roundabout$ModifyEntity = false;
        }
        if (ConfigManager.getClientConfig().renderArmorOnPlayerCloneAbilities) {
            this.renderArmorPiece($$0, $$1, $$3, EquipmentSlot.CHEST, $$2, this.getArmorModel(EquipmentSlot.CHEST));
            this.renderArmorPiece($$0, $$1, $$3, EquipmentSlot.LEGS, $$2, this.getArmorModel(EquipmentSlot.LEGS));
            this.renderArmorPiece($$0, $$1, $$3, EquipmentSlot.FEET, $$2, this.getArmorModel(EquipmentSlot.FEET));
            this.renderArmorPiece($$0, $$1, $$3, EquipmentSlot.HEAD, $$2, this.getArmorModel(EquipmentSlot.HEAD));
        }
    }

    private void renderArmorPiece(PoseStack $$0, MultiBufferSource $$1, T entity, EquipmentSlot slot, int $$4, A model) {
        ItemStack itemStack = store(entity.getItemBySlot(slot));
        if (itemStack.getItem() instanceof ArmorItem armorItem) {
            if (armorItem.getEquipmentSlot() == slot) {
                this.getParentModel().copyPropertiesTo2(model);
                this.setPartVisibility(model, slot);
                net.minecraft.client.model.Model model2 = ClientPlatform.PLATFORM_ACCESS_CLIENT.getArmorModelHook(entity, itemStack, slot, model);
                Model usethis = model;
                if (model2 != null){
                    usethis = model2;
                }
                boolean flag = this.usesInnerModel(slot);
                ArmorMaterial armorMaterial = armorItem.getMaterial().value();
                int dyeColor = itemStack.is(ItemTags.DYEABLE) ? DyedItemColor.getOrDefault(itemStack, -6265536) : -1;
                for (ArmorMaterial.Layer layer : armorMaterial.layers()) {
                    int layerColor = layer.dyeable() ? FastColor.ARGB32.opaque(dyeColor) : -1;
                    this.renderModel($$0, $$1, $$4, usethis, layerColor, layer.texture(flag));
                }

                ArmorTrim armorTrim = itemStack.get(DataComponents.TRIM);
                if (armorTrim != null) {
                    this.renderTrim(armorItem.getMaterial(), $$0, $$1, $$4, armorTrim, model, flag);
                }
                if (itemStack.hasFoil()) {
                    this.renderGlint($$0, $$1, $$4, model);
                }
            }
        }
    }

    public ItemStack store(ItemStack stack){
        if (roundabout$ModifyEntity) {
            ItemStack rewrite;
            roundabout$ArmorPhase++;
            if (roundabout$ArmorPhase == 1){
                if (roundabout$RenderChest != null) {
                    return roundabout$RenderChest;
                }
            } else if (roundabout$ArmorPhase == 2){
                if (roundabout$RenderLegs != null) {
                    return roundabout$RenderLegs;
                }
            } else if (roundabout$ArmorPhase == 3){
                if (roundabout$RenderBoots != null) {
                    return roundabout$RenderBoots;
                }
            } else {
                if (roundabout$RenderHead != null) {
                    return roundabout$RenderHead;
                }
            }
            return stack;
        } else {
            return stack;
        }
    }

    protected void setPartVisibility(A $$0, EquipmentSlot $$1) {
        $$0.setAllVisible(false);
        switch ($$1) {
            case HEAD:
                $$0.head.visible = true;
                $$0.hat.visible = true;
                break;
            case CHEST:
                $$0.body.visible = true;
                $$0.rightArm.visible = true;
                $$0.leftArm.visible = true;
                break;
            case LEGS:
                $$0.body.visible = true;
                $$0.rightLeg.visible = true;
                $$0.leftLeg.visible = true;
                break;
            case FEET:
                $$0.rightLeg.visible = true;
                $$0.leftLeg.visible = true;
        }
    }

    private void renderModel(PoseStack $$0, MultiBufferSource $$1, int $$2, net.minecraft.client.model.Model $$3, int $$4, ResourceLocation $$5) {
        VertexConsumer $$6 = $$1.getBuffer(RenderType.armorCutoutNoCull($$5));
        $$3.renderToBuffer($$0, $$6, $$2, OverlayTexture.NO_OVERLAY, $$4);
    }

    private void renderTrim(Holder<ArmorMaterial> $$0, PoseStack $$1, MultiBufferSource $$2, int $$3, ArmorTrim $$4, A $$5, boolean $$6) {
        TextureAtlasSprite $$7 = this.armorTrimAtlas.getSprite($$6 ? $$4.innerTexture($$0) : $$4.outerTexture($$0));
        VertexConsumer $$8 = $$7.wrap($$2.getBuffer(Sheets.armorTrimsSheet($$4.pattern().value().decal())));
        $$5.renderToBuffer($$1, $$8, $$3, OverlayTexture.NO_OVERLAY, -1);
    }

    private void renderGlint(PoseStack $$0, MultiBufferSource $$1, int $$2, A $$3) {
        $$3.renderToBuffer($$0, $$1.getBuffer(RenderType.armorEntityGlint()), $$2, OverlayTexture.NO_OVERLAY, -1);
    }

    private A getArmorModel(EquipmentSlot $$0) {
        return this.usesInnerModel($$0) ? this.innerModel : this.outerModel;
    }

    private boolean usesInnerModel(EquipmentSlot $$0) {
        return $$0 == EquipmentSlot.LEGS;
    }
}
