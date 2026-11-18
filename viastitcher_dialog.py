#!/usr/bin/env python

# ViaStitcher for pcbnew
# This is the plugin WX dialog
# (c) Michele Santucci 2019
#
import random
import time
from json import JSONDecodeError

import wx
import pcbnew
import math

from .viastitcher_gui import viastitcher_gui
from .localization import _
from .adaptive_fill import (Region, ViaIndex, refill, validate_settings,
                            capsule_section, perimeter_points, walk_contour, fill_gaps,
                            oriented_ring, point_in_ring)

numpy_available = False
try:
    import numpy as np

    numpy_available = True
except Exception:
    from math import sqrt, pow
import json

__version__ = "0.3.4"
__plugin_name__ = "ViaStitcher"
__plugin_config_key__ = "ViaStitcher"
# Continue accepting the marker written before the public plugin rename.
__legacy_plugin_config_key__ = "ViaStitching"
# __timecode__ = 1972
# This persistent prefix is intentionally unchanged so existing via groups are
# still found and cleared after upgrading to ViaStitcher.
__viagroupname_base__ = "VIA_STITCHING_GROUP"
__plugin_config_layer_name__ = "plugins.config"

GUI_defaults = {
    "to_units": {5: pcbnew.ToMils, 1: pcbnew.ToMM},
    "from_units": {5: pcbnew.FromMils, 1: pcbnew.FromMM},
    "unit_labels": {5: "mils", 1: "mm"},
    "spacing": {5: "40", 1: "1"},
    "offset": {5: "0", 1: "0"},
}

# Vias removed by Clear stay referenced so Python never frees memory KiCad
# may still reference.
_detached_vias = []

class FillCancelled(Exception):
    """Raised from a progress tick when the user presses Cancel."""


class _Progress:
    """Throttled, cancellable progress window shared by all fill phases."""

    def __init__(self, parent):
        self.dialog = wx.ProgressDialog(
            _("ViaStitcher"), _("Starting..."), maximum=1000, parent=parent,
            style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_ELAPSED_TIME | wx.PD_AUTO_HIDE)
        self.last = 0.0

    def tick(self, message, fraction=None, force=False):
        now = time.monotonic()
        if not force and now - self.last < 0.15:
            return
        self.last = now
        if fraction is None:
            keep_going, _skip = self.dialog.Pulse(message)
        else:
            keep_going, _skip = self.dialog.Update(
                max(0, min(999, int(fraction * 1000))), message)
        if not keep_going:
            raise FillCancelled()

    def close(self):
        self.dialog.Destroy()


FILL_STYLES = ("Standard", "Stagger", "Randomize")


def _via_width(via, layer=None):
    """KiCad 10 requires a layer when querying padstack-based via diameters."""
    try:
        return via.GetWidth(via.GetLayer() if layer is None else layer)
    except TypeError:
        return via.GetWidth()


class ViaStitcherDialog(viastitcher_gui):
    """Class that gathers all the GUI controls."""

    def __init__(self, board):
        """Initialize the brand new instance."""

        super(ViaStitcherDialog, self).__init__(None)
        self.initialized = False
        self.viagroupname = None
        self.SetTitle(_("{0} v{1}").format(__plugin_name__, __version__))
        self.Bind(wx.EVT_CLOSE, self.onCloseWindow)
        self.m_btnCancel.Bind(wx.EVT_BUTTON, self.onCloseWindow)
        self.m_btnOk.Bind(wx.EVT_BUTTON, self.onProcessAction)
        self.m_btnClear.Bind(wx.EVT_BUTTON, self.onClearAction)
        self.board = board
        self.randomize = False
        self.pcb_group = None
        self.clearance = 0
        self.board_edges = []
        self.config_layer = 0
        self.config_textbox = None
        self.area = None
        self.net = None
        self.config = {}
        self._load_board_rules()

        self.getConfigLayer()

        for d in pcbnew.GetBoard().GetDrawings():
            if d.GetLayerName() == "Edge.Cuts":
                self.board_edges.append(d)
            if (d.GetLayerName() == __plugin_config_layer_name__
                    or d.GetLayer() == self.config_layer):
                try:
                    new_config = json.loads(d.GetText())
                    if (
                        __plugin_config_key__ in new_config.keys()
                        or __legacy_plugin_config_key__ in new_config.keys()
                    ):
                        self.config_textbox = d
                        self.config = new_config
                except (JSONDecodeError, AttributeError):
                    pass

        # Use the same unit set int PCBNEW
        self.ToUserUnit = None
        self.FromUserUnit = None
        units_mode = pcbnew.GetUserUnits()
        if units_mode == -1:
            wx.MessageBox(_("Not a valid frame"))
            self.Destroy()
            return

        # Check user unit is valid (Mils or MM)
        if units_mode not in GUI_defaults["to_units"]:
            wx.MessageBox(_("Unsupported unit selected"))
            self.Destroy()
            return

        # Check for selected area
        if not self.GetAreaConfig():
            wx.MessageBox(_("Please select a valid area"))
            self.Destroy()
            return

        # Populate nets checkbox
        self.PopulateNets()

        self.ToUserUnit = GUI_defaults["to_units"][units_mode]
        self.FromUserUnit = GUI_defaults["from_units"][units_mode]
        self.m_lblUnit1.SetLabel(_(GUI_defaults["unit_labels"][units_mode]))
        self.m_lblUnit2.SetLabel(_(GUI_defaults["unit_labels"][units_mode]))
        self.m_lblUnit3.SetLabel(_(GUI_defaults["unit_labels"][units_mode]))

        defaults = self.config.get(self.area.GetZoneName(), {})
        self.viagroupname = __viagroupname_base__ + self.area.GetZoneName()

        # Search trough groups
        for group in self.board.Groups():
            if group.GetName() == self.viagroupname:
                self.pcb_group = group

        self.m_txtVSpacing.SetValue(
            defaults.get("VSpacing", GUI_defaults["spacing"][units_mode])
        )
        self.m_txtHSpacing.SetValue(
            defaults.get("HSpacing", GUI_defaults["spacing"][units_mode])
        )
        self.m_txtVOffset.SetValue(
            defaults.get("VOffset", GUI_defaults["offset"][units_mode])
        )
        self.m_txtHOffset.SetValue(
            defaults.get("HOffset", GUI_defaults["offset"][units_mode])
        )
        self.m_txtClearance.SetValue(defaults.get("Clearance", "0"))
        self.m_cbFillStyle.SetSelection(self._get_fill_style_index(defaults))
        self.m_chkAllCopperLayers.SetValue(
            defaults.get("RequireAllCopperLayers", defaults.get("OnlyFilledCopper", False))
        )

        self.m_chkPerimeter.SetValue(defaults.get("PerimeterFirst", False))
        self.m_txtPerimeterStep.SetValue(str(defaults.get(
            "PerimeterStep", GUI_defaults["spacing"][units_mode])))
        self.m_txtPerimeterInset.SetValue(str(defaults.get("PerimeterInset", "0")))
        self.m_txtPerimeterCutout.SetValue(str(defaults.get(
            "PerimeterMinCutout", "%g" % round(self.ToUserUnit(pcbnew.FromMM(5)), 3))))
        self.m_cbPerimeterDirection.SetSelection(
            1 if defaults.get("PerimeterDirection", "Clockwise") == "Counterclockwise" else 0)
        self.m_chkPerimeterOnly.SetValue(defaults.get("PerimeterOnly", False))
        self.m_chkFillGaps.SetValue(defaults.get("FillGaps", True))
        self.m_txtGapDistance.SetValue(str(defaults.get(
            "GapDistance", "%g" % round(self.ToUserUnit(pcbnew.FromMM(3)), 3))))
        self.m_chkFillGaps.Bind(wx.EVT_CHECKBOX, self.onGapsChanged)
        self.onGapsChanged()
        self.m_chkPerimeter.Bind(wx.EVT_CHECKBOX, self.onPerimeterChanged)
        self.onPerimeterChanged()

        self.m_chkAdaptiveFill.SetValue(defaults.get("AdaptiveFill", False))
        self.m_txtMinSpacing.SetValue(str(defaults.get("MinSpacingPercent", "80")))
        self.m_txtMaxSpacing.SetValue(str(defaults.get("MaxSpacingPercent", "150")))
        self.m_chkAdaptiveFill.Bind(wx.EVT_CHECKBOX, self.onAdaptiveFillChanged)
        self.onAdaptiveFillChanged()

        # Get default Vias dimensions
        via_size = None
        via_drill = None
        # Prefer the via dimensions currently selected in Board Setup.
        design_settings = self.board.GetDesignSettings()
        if hasattr(design_settings, "GetCurrentViaSize"):
            via_size = design_settings.GetCurrentViaSize()
        if hasattr(design_settings, "GetCurrentViaDrill"):
            via_drill = design_settings.GetCurrentViaDrill()

        # Otherwise use the last predefined via size, then the board minimums.
        if not via_size or not via_drill:
            for via_dims in self.board.GetViasDimensionsList():
                via_size = via_dims.m_Diameter
                via_drill = via_dims.m_Drill
        if not via_size or not via_drill:
            via_size = getattr(design_settings, "m_ViasMinSize", 0)
            via_drill = getattr(design_settings, "m_MinThroughDrill", 0)

        if not via_size or not via_drill:
            wx.MessageBox(
                _("Please set a valid via diameter and drill size in Board Setup")
            )
            self.Destroy()
            return

        self.m_txtViaSize.SetValue("%.6f" % self.ToUserUnit(via_size))
        self.m_txtViaDrillSize.SetValue("%.6f" % self.ToUserUnit(via_drill))
        self._populate_via_presets(design_settings, via_size, via_drill)
        self.overlappings = None
        self.initialized = True

    def _load_board_rules(self):
        """Take margins from Board Setup constraints instead of fixed values.

        Falls back to the previous constants when the KiCad version does not
        expose a setting.
        """
        ds = self.board.GetDesignSettings()

        def rule(name, fallback_mm):
            value = getattr(ds, name, None)
            return int(value) if isinstance(value, (int, float)) and value > 0 \
                else pcbnew.FromMM(fallback_mm)

        # Copper clearance kept to foreign pads, tracks and vias: the larger of
        # the board minimum and the default net class clearance, plus 10 um so
        # a via flush against the limit survives rounding in DRC.
        self.safe_margin = rule("m_MinClearance", 0.35)
        try:
            default_class = ds.m_NetSettings.GetDefaultNetclass()
            class_clearance = default_class.GetClearance() if default_class.HasClearance() else 0
            self.safe_margin = max(self.safe_margin, int(class_clearance or 0))
        except (AttributeError, TypeError, RuntimeError):
            pass
        self.safe_margin += pcbnew.FromMM(0.01)
        # Hole-to-hole: minimum wall between drills of neighbouring vias.
        self.min_hole_dist = rule("m_HoleToHoleMin", 0.5)
        # Copper-to-edge: minimum distance from copper to Edge.Cuts.
        self.edge_clearance = rule("m_CopperEdgeClearance", 0.5)

    @staticmethod
    def _get_fill_style_index(defaults):
        """Read the new style setting or migrate legacy checkbox settings."""
        fill_style = defaults.get("FillStyle")
        if fill_style in FILL_STYLES:
            return FILL_STYLES.index(fill_style)

        # Old configurations could enable both checkboxes. Randomize takes
        # precedence because the new selector intentionally makes styles
        # mutually exclusive.
        if defaults.get("Randomize", False):
            return FILL_STYLES.index("Randomize")
        if defaults.get("Stagger", False):
            return FILL_STYLES.index("Stagger")
        return FILL_STYLES.index("Standard")

    def _get_fill_style(self):
        selection = self.m_cbFillStyle.GetSelection()
        if 0 <= selection < len(FILL_STYLES):
            return FILL_STYLES[selection]
        return "Standard"


    def GetOverlappingItems(self):
        """Collect overlapping items.
        Every bounding box of any item found is a candidate to be inspected for overlapping.
        """

        area_bbox = self.area.GetBoundingBox()

        if hasattr(self.board, "GetModules"):
            modules = self.board.GetModules()
        else:
            modules = self.board.GetFootprints()

        tracks = self.board.GetTracks()

        self.overlappings = []

        # Rule areas are independent of net and zone name. Keep all of them:
        # a via's copper can cross an outline even when its center cannot.
        for zone in self.board.Zones():
            self.overlappings.append(zone)

        for item in tracks:
            if (type(item) is pcbnew.PCB_VIA) and (
                item.GetBoundingBox().Intersects(area_bbox)
            ):
                self.overlappings.append(item)
            if type(item) is pcbnew.PCB_TRACK:
                self.overlappings.append(item)

        for item in modules:
            if item.GetBoundingBox().Intersects(area_bbox):
                for pad in item.Pads():
                    self.overlappings.append(pad)
            # Footprint rule areas may extend beyond the footprint's body.
            for zone in item.Zones():
                self.overlappings.append(zone)

    def GetAreaConfig(self):
        """Check selected area (if any) and verify if it is a valid container for vias.

        Returns:
            bool: Returns True if an area/zone is selected and matches the implant criteria, False otherwise.
        """

        for i in range(0, self.board.GetAreaCount()):
            area = self.board.GetArea(i)
            if area.IsSelected():
                if not area.IsOnCopperLayer():
                    return False
                elif (
                    hasattr(area, "GetDoNotAllowCopperPour")
                    and area.GetDoNotAllowCopperPour()
                ):
                    return False
                elif (
                    hasattr(area, "GetDoNotAllowZoneFills")
                    and area.GetDoNotAllowZoneFills()
                ):
                    return False
                self.area = area
                self.net = area.GetNetname()
                return True

        return False

    def PopulateNets(self):
        """Populate nets widget."""

        nets = self.board.GetNetsByName()

        # Tricky loop, the iterator should return two values, unluckly I'm not able to use the
        # first value of the couple so I'm recycling it as netname.
        for netname, net in nets.items():
            netname = net.GetNetname()
            if (netname != None) and (netname != ""):
                self.m_cbNet.Append(netname)

        # Select the net used by area (if any)
        if self.net != None:
            index = self.m_cbNet.FindString(self.net)
            self.m_cbNet.Select(index)

    def _detach_via(self, via):
        """Remove a via from its group and the board without freeing it.

        board.Remove() hands ownership to Python, which frees the via at the
        end of the call while KiCad's group, selection and view may still point
        at it; the next pcbnew.Refresh() then crashes. Remove it from its group
        first, detach it natively, and keep the wrapper alive for the session.
        """
        group = via.GetParentGroup()
        if group is not None:
            group.RemoveItem(via)
        self.board.RemoveNative(via)
        via.thisown = False
        _detached_vias.append(via)

    def ClearArea(self):
        """Clear vias placed by the plugin (group) or matching size/drill/net."""

        own_only = self.m_chkClearOwn.IsChecked()
        netname = self.m_cbNet.GetStringSelection()
        targets = []

        if own_only:
            # Snapshot first: removing items while iterating a live KiCad
            # container skips entries and can invalidate the iterator.
            for group in list(self.board.Groups()):
                if group.GetName() == self.viagroupname:
                    targets.extend(item for item in list(group.GetItems())
                                   if isinstance(item, pcbnew.PCB_VIA))
        else:
            try:
                drillsize = self.FromUserUnit(float(self.m_txtViaDrillSize.GetValue()))
                viasize = self.FromUserUnit(float(self.m_txtViaSize.GetValue()))
            except ValueError:
                wx.MessageBox(_("Enter valid via size and drill values."))
                return
            for item in list(self.board.GetTracks()):
                if (isinstance(item, pcbnew.PCB_VIA)
                        and item.GetNetname() == netname
                        and abs(item.GetDrillValue() - drillsize) <= 10
                        and abs(_via_width(item) - viasize) <= 10
                        and any(self.area.HitTestFilledArea(layer, item.GetPosition(), 0)
                                for layer in self.area.GetLayerSet().Seq())):
                    targets.append(item)

        for via in targets:
            self._detach_via(via)

        if targets:
            wx.MessageBox(_("Removed: %d vias!") % len(targets))
            pcbnew.Refresh()
        else:
            wx.MessageBox(_("No matching vias found."))

    def CheckClearance(self, via, area, clearance):
        """Check if position specified by p1 comply with given clearance in area.

        Parameters:
            p1 (wxPoint): Position to test
            area (pcbnew.ZONE_CONTAINER): Area
            clearance (int): Clearance value

        Returns:
            bool: True if p1 position comply with clearance value False otherwise.

        """
        p1 = via.GetPosition()
        corners = area.GetNumCorners()
        # Calculate minimum distance from corners
        # TODO: remove?
        for i in range(corners):
            corner = area.GetCornerPosition(i)
            # Handle both VECTOR2I and wxPoint
            if hasattr(corner, "getWxPoint"):
                p2 = corner.getWxPoint()
            else:
                p2 = corner  # VECTOR2I can be used directly
            # Avoid subtracting SWIG geometry objects directly: on KiCad 7
            # GetCornerPosition().getWxPoint() may return wxPoint while
            # via.GetPosition() returns VECTOR2I.
            the_distance = math.hypot(
                p2.x - p1.x,
                p2.y - p1.y,
            )

            if the_distance < clearance:
                return False

        for i in range(corners):
            corner1 = area.GetCornerPosition(i)
            corner2 = area.GetCornerPosition((i + 1) % corners)
            # Handle both VECTOR2I and wxPoint
            if hasattr(corner1, "getWxPoint"):
                pc1 = corner1.getWxPoint()
                pc2 = corner2.getWxPoint()
            else:
                pc1 = corner1  # VECTOR2I can be used directly
                pc2 = corner2
            the_distance, _ = pnt2line(p1, pc1, pc2)

            if the_distance <= clearance:
                return False

        for edge in self.board_edges:
            if edge.ShowShape() == "Line":
                the_distance, _ = pnt2line(p1, edge.GetStart(), edge.GetEnd())
                if the_distance <= clearance + _via_width(via) / 2:
                    return False
            if edge.ShowShape() == "Arc":
                # distance from center of Arc and with angle within Arc angle should be outside Arc radius +- clearance + via Width/2
                center = edge.GetPosition()
                start = edge.GetStart()
                end = edge.GetEnd()
                radius = norm(center - end)
                dist = norm(p1 - center)
                if (
                    radius - (self.clearance + _via_width(via) / 2)
                    < dist
                    < radius + (self.clearance + _via_width(via) / 2)
                ):
                    # via is in range need to check the angle
                    start_angle = math.atan2((start - center).y, (start - center).x)
                    end_angle = math.atan2((end - center).y, (end - center).x)
                    if end_angle < start_angle:
                        end_angle += 2 * math.pi
                    point_angle = math.atan2((p1 - center).y, (p1 - center).x)
                    if start_angle <= point_angle <= end_angle:
                        return False

        return True

    def _local_clearance(self, item, kind):
        """Clearance override set on the item or, for pads, its footprint."""
        if kind not in ("pad", "track", "via"):
            return 0
        values = []
        try:
            netname = item.GetNetname()
            netclass = self.board.GetDesignSettings().m_NetSettings.GetEffectiveNetClass(netname)
            if netclass.HasClearance():
                values.append(int(netclass.GetClearance()))
        except (AttributeError, TypeError, ValueError, RuntimeError):
            pass
        try:
            values.append(int(item.GetLocalClearance() or 0))
        except (AttributeError, TypeError, ValueError):
            pass
        if kind == "pad":
            try:
                values.append(int(item.GetParentFootprint().GetLocalClearance() or 0))
            except (AttributeError, TypeError, ValueError):
                pass
        return max(values or [0])

    def _overlap_entries(self):
        """Pre-digested view of ``self.overlappings`` for fast collision checks.

        Reading bounding boxes, nets and positions through the SWIG wrappers
        costs far more than the geometry itself, so they are read once per
        item (and incrementally for vias added during the run).
        """
        cache = getattr(self, "_overlap_cache", None)
        if cache is None or cache[0] is not self.overlappings:
            cache = (self.overlappings, [], 0)
        source, entries, done = cache
        for item in source[done:]:
            name = type(item).__name__
            if name in ("ZONE", "FP_ZONE", "PCB_ZONE", "ZONE_CONTAINER"):
                is_rule_area = (item.GetIsRuleArea() if hasattr(item, "GetIsRuleArea")
                                else item.GetIsKeepout())
                if not (is_rule_area and item.GetDoNotAllowVias()):
                    continue
                kind = "rule"
            elif type(item) is pcbnew.PAD:
                kind = "pad"
            elif type(item) is pcbnew.PCB_VIA:
                kind = "via"
            elif type(item) is pcbnew.PCB_TRACK:
                kind = "track"
            else:
                continue
            box = item.GetBoundingBox()
            position = item.GetPosition() if kind == "via" else None
            entries.append((
                kind, item, box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom(),
                item.GetNetCode() if hasattr(item, "GetNetCode") else -1,
                position.x if position else 0, position.y if position else 0,
                _via_width(item) if kind == "via" else (item.GetWidth() if kind == "track" else 0),
                item.GetDrillValue() if kind == "via" else 0,
                frozenset(item.GetLayerSet().Seq()) if kind in ("pad", "rule") else None,
                self._local_clearance(item, kind)))
        self._overlap_cache = (source, entries, len(source))
        return entries

    def _base_margin(self):
        """Clearance every neighbour must keep: board/default minimum, raised to
        the clearance of the stitching net's own net class."""
        name = self.m_cbNet.GetStringSelection()
        cache = getattr(self, "_margin_cache", None)
        if cache is None or cache[0] != name:
            margin = self.safe_margin
            try:
                netclass = self.board.GetDesignSettings().m_NetSettings.GetEffectiveNetClass(name)
                if netclass.HasClearance():
                    margin = max(margin, int(netclass.GetClearance()) + pcbnew.FromMM(0.01))
            except (AttributeError, TypeError, ValueError, RuntimeError):
                pass
            cache = (name, margin)
            self._margin_cache = cache
        return cache[1]

    def CheckOverlap(self, via):
        """Check if via overlaps or interfere with other items on the board."""

        safe_margin = self._base_margin()
        min_hole_dist = self.min_hole_dist

        # --- 0. Edge ccuts check (Edge.Cuts) ---
        # set edge cuts range clearance (es. 0.5 mm)
        edge_clearance = self.edge_clearance
        # Tolerance: a via flush with a zone that is already inset by the
        # edge clearance sits exactly on the limit and must not be rejected.
        check_dist = int(_via_width(via) // 2 + edge_clearance - pcbnew.FromMM(0.005))

        for edge in self.board_edges:
            if edge.HitTest(via.GetPosition(), check_dist):
                return True
        # ---------------------------------------------

        position = via.GetPosition()
        px, py = position.x, position.y
        netcode = via.GetNetCode()
        via_width = _via_width(via)
        via_radius = via_width / 2
        via_layers = None

        for entry in self._overlap_entries():
            kind, item, left, top, right, bottom, item_net, ix, iy, item_width, item_drill, layers, local = entry
            # Items may carry their own (larger) clearance override.
            margin = safe_margin if local <= safe_margin else local
            reach = via_radius + margin

            if kind == "rule":
                # Rule areas have outlines, not filled copper. Check the actual
                # via layer span and copper radius before ignoring zones.
                if (px < left - via_radius or px > right + via_radius
                        or py < top - via_radius or py > bottom + via_radius):
                    continue
                common_layers = [layer for layer in set(via.GetLayerSet().Seq()) & layers
                                 if pcbnew.IsCopperLayer(layer)]
                if common_layers:
                    radius = int(math.ceil(max(_via_width(via, layer)
                                               for layer in common_layers) / 2))
                    if item.Outline().Collide(position, radius):
                        return True
                continue

            same_net = item_net == netcode
            if kind == "track":
                if same_net:
                    continue
                # Cheap bounding-box reject before any exact distance maths.
                if (px + reach < left or px - reach > right
                        or py + reach < top or py - reach > bottom):
                    continue
                dist, _ = pnt2line(position, item.GetStart(), item.GetEnd())
                if dist <= self.clearance + item_width // 2 + via_radius + margin:
                    return True
            elif kind == "via":
                if same_net:
                    # Hole-to-hole rule, and also keep annular rings apart so
                    # neighbouring stitching vias never sit on top of each other.
                    dist = math.hypot(px - ix, py - iy)
                    if dist < max(via.GetDrillValue() / 2 + item_drill / 2 + min_hole_dist,
                                  (via_width + item_width) / 2 + safe_margin):
                        return True
                elif not (px + reach < left or px - reach > right
                          or py + reach < top or py - reach > bottom):
                    return True
            elif kind == "pad":
                if (px + reach < left or px - reach > right
                        or py + reach < top or py - reach > bottom):
                    continue
                if via_layers is None:
                    via_layers = set(via.GetLayerSet().Seq())
                common_layers = via_layers & layers
                if common_layers:
                    accuracy = int(via_width // 2 + margin)
                    if any(item.HitTest(position, accuracy, layer) for layer in common_layers):
                        return True

        return False
        for item in self.overlappings:
            if type(item) is pcbnew.PAD:
                # Check with HitTest() rather than GetBoundingBox() to handle round+custom pad shapes
                via_layers = set(via.GetLayerSet().Seq())
                pad_layers = set(item.GetLayerSet().Seq())
                common_layers = via_layers & pad_layers
                if common_layers:
                    p = via.GetPosition()
                    accuracy = _via_width(via) // 2
                    if any(item.HitTest(p, accuracy, layer) for layer in common_layers):
                        return True
            elif type(item) is pcbnew.PCB_VIA:
                # Overlapping with vias work best if checking is performed by intersection
                if item.GetBoundingBox().Intersects(via.GetBoundingBox()):
                    return True
            elif type(item).__name__ in [
                "ZONE",
                "FP_ZONE",
                "PCB_ZONE",
                "ZONE_CONTAINER",
            ]:
                via_layers = set(via.GetLayerSet().Seq())
                zone_layers = set(item.GetLayerSet().Seq())
                common_layers = via_layers & zone_layers
                if common_layers:
                    p = via.GetPosition()
                    accuracy = _via_width(via) // 2
                    if any(
                        item.HitTestFilledArea(layer, p, accuracy)
                        for layer in common_layers
                    ):
                        return True
            elif type(item) is pcbnew.PCB_TRACK:
                if item.GetBoundingBox().Intersects(via.GetBoundingBox()):
                    width = item.GetWidth()
                    dist, _ = pnt2line(
                        via.GetPosition(), item.GetStart(), item.GetEnd()
                    )
                    if dist <= self.clearance + width // 2 + _via_width(via) / 2:
                        return True
        return False

    def HasFilledCopperAt(self, position, layers, netcode, radius):
        """Return whether the selected net has filled copper around a via."""

        cache = getattr(self, "_zone_cache", None)
        if cache is None or cache[0] != netcode:
            zones = [zone for zone in self.board.Zones() if zone.GetNetCode() == netcode]
            cache = (netcode, [(zone, set(zone.GetLayerSet().Seq())) for zone in zones])
            self._zone_cache = cache
        # The gap stage relaxes "all layers" to the outer pair: it only
        # serves places where the strict grid could not place a via.
        required = (len(layers) if self.m_chkAllCopperLayers.GetValue()
                    and not getattr(self, "_relaxed_layers", False) else 2)
        by_layer = [(layer, [zone for zone, zone_layers in cache[1] if layer in zone_layers])
                    for layer in layers]
        # Reject missing layers before spending boundary samples on other layers.
        candidates = [(layer, zones) for layer, zones in by_layer
                      if any(zone.HitTestFilledArea(layer, position, 0) for zone in zones)]
        if len(candidates) < required:
            return False
        # The via's pads on the outer layers must always sit on copper: a pad
        # hanging in a clearance cut-out is useless and breaks DRC after refill.
        outer = [layer for layer in (pcbnew.F_Cu, pcbnew.B_Cu) if layer in layers]
        if any(layer not in {c[0] for c in candidates} for layer in outer):
            return False
        samples = [self._point((position.x + radius * math.cos(i * math.pi / 8),
                                position.y + radius * math.sin(i * math.pi / 8)))
                   # Opposite points first: a via straddling an edge fails fast.
                   for i in (0, 8, 4, 12, 2, 10, 6, 14, 1, 9, 5, 13, 3, 11, 7, 15)]
        connected = set()
        # Outer layers first: they are mandatory, so a failure ends the search.
        ordered = sorted(candidates, key=lambda c: c[0] not in outer)
        for layer, zones in ordered:
            if all(any(zone.HitTestFilledArea(layer, sample, 0) for zone in zones)
                   for sample in samples):
                connected.add(layer)
            elif layer in outer:
                return False
        return len(connected) >= required

    def _copper_layers(self):
        return [layer for layer in self.board.GetEnabledLayers().Seq()
                if pcbnew.IsCopperLayer(layer)]

    def onAdaptiveFillChanged(self, event=None):
        enabled = self.m_chkAdaptiveFill.GetValue()
        self.m_txtMinSpacing.Enable(enabled)
        self.m_txtMaxSpacing.Enable(enabled)

    def _populate_via_presets(self, design_settings, current_size, current_drill):
        """Fill the preset list from Board Setup via sizes and select a match."""
        presets = []

        def add(size, drill, label=None):
            if size and drill and (size, drill) not in [(p[0], p[1]) for p in presets]:
                presets.append((int(size), int(drill), label))

        add(current_size, current_drill, _("Current"))
        for dims in self.board.GetViasDimensionsList():
            add(dims.m_Diameter, dims.m_Drill)
        self.via_presets = presets
        self.m_cbViaPreset.Clear()
        self.m_cbViaPreset.Append(_("Custom"))
        for size, drill, label in presets:
            text = "%s / %s %s" % (
                ("%.4f" % self.ToUserUnit(size)).rstrip("0").rstrip("."),
                ("%.4f" % self.ToUserUnit(drill)).rstrip("0").rstrip("."),
                self.m_lblUnit1.GetLabel())
            self.m_cbViaPreset.Append(text if not label else "%s: %s" % (label, text))
        self.m_cbViaPreset.SetSelection(1 if presets else 0)
        self.m_cbViaPreset.Bind(wx.EVT_COMBOBOX, self.onViaPresetChanged)
        self.m_txtViaSize.Bind(wx.EVT_TEXT, self.onViaValueEdited)
        self.m_txtViaDrillSize.Bind(wx.EVT_TEXT, self.onViaValueEdited)

    def onViaPresetChanged(self, event=None):
        index = self.m_cbViaPreset.GetSelection() - 1
        if 0 <= index < len(self.via_presets):
            size, drill, _label = self.via_presets[index]
            self.m_txtViaSize.ChangeValue("%.6f" % self.ToUserUnit(size))
            self.m_txtViaDrillSize.ChangeValue("%.6f" % self.ToUserUnit(drill))

    def onViaValueEdited(self, event=None):
        # Manual edits switch the selector back to "Custom".
        if getattr(self, "initialized", False) and self.m_cbViaPreset.GetSelection() != 0:
            self.m_cbViaPreset.SetSelection(0)
        if event:
            event.Skip()

    def onPerimeterChanged(self, event=None):
        enabled = self.m_chkPerimeter.GetValue()
        self.m_txtPerimeterStep.Enable(enabled)
        self.m_txtPerimeterInset.Enable(enabled)
        self.m_cbPerimeterDirection.Enable(enabled)
        self.m_txtPerimeterCutout.Enable(enabled)
        self.m_chkPerimeterOnly.Enable(enabled)

    def onGapsChanged(self, event=None):
        self.m_txtGapDistance.Enable(self.m_chkFillGaps.GetValue())

    def _read_fill_settings(self):
        """Validate everything before assigning a zone name or writing config."""
        def number(control):
            value = float(control.GetValue())
            if not math.isfinite(value):
                raise ValueError("Non-finite value")
            return value

        self.fill_settings = {
            "drill": self.FromUserUnit(number(self.m_txtViaDrillSize)),
            "diameter": self.FromUserUnit(number(self.m_txtViaSize)),
            "pitch": (self.FromUserUnit(number(self.m_txtHSpacing)),
                      self.FromUserUnit(number(self.m_txtVSpacing))),
            "offset": (self.FromUserUnit(number(self.m_txtHOffset)),
                       self.FromUserUnit(number(self.m_txtVOffset))),
            "clearance": self.FromUserUnit(number(self.m_txtClearance)),
            "adaptive": self.m_chkAdaptiveFill.GetValue(),
            "perimeter": self.m_chkPerimeter.GetValue(),
            "perimeter_only": self.m_chkPerimeter.GetValue() and self.m_chkPerimeterOnly.GetValue(),
            "perimeter_clockwise": self.m_cbPerimeterDirection.GetSelection() == 0,
            "gaps": self.m_chkFillGaps.GetValue(),
        }
        settings = self.fill_settings
        if settings["gaps"]:
            settings["gap_distance"] = self.FromUserUnit(number(self.m_txtGapDistance))
            if settings["gap_distance"] <= settings["diameter"]:
                raise ValueError("Invalid gap distance")
        if settings["perimeter"]:
            settings["perimeter_step"] = self.FromUserUnit(number(self.m_txtPerimeterStep))
            settings["perimeter_inset"] = self.FromUserUnit(number(self.m_txtPerimeterInset))
            # A step below the via diameter would stack overlapping vias and
            # can create an enormous number of them on a detailed contour.
            settings["perimeter_min_cutout"] = self.FromUserUnit(number(self.m_txtPerimeterCutout))
            if settings["perimeter_min_cutout"] < 0:
                raise ValueError("Invalid cut-out size")
            if (settings["perimeter_step"] < settings["diameter"]
                    or settings["perimeter_inset"] < 0):
                raise ValueError("Invalid perimeter step or inset")
        settings["minimum"] = number(self.m_txtMinSpacing) / 100 if settings["adaptive"] else 0.8
        settings["maximum"] = number(self.m_txtMaxSpacing) / 100 if settings["adaptive"] else 1.5
        validate_settings(settings["pitch"], settings["diameter"],
                          settings["minimum"], settings["maximum"])
        if not 0 < settings["drill"] < settings["diameter"] or settings["clearance"] < 0:
            raise ValueError("Invalid via geometry or clearance")
        if not self.m_cbNet.GetStringSelection():
            raise ValueError("No net selected")

    def _filled_regions(self):
        """Snapshot the selected zone's real filled outlines and holes per layer."""
        regions = []
        def points(chain):
            return [(chain.CPoint(i).x, chain.CPoint(i).y)
                    for i in range(chain.PointCount())]
        for layer in self.area.GetLayerSet().Seq():
            polygons = self.area.GetFilledPolysList(layer)
            for i in range(polygons.OutlineCount()):
                outline = points(polygons.COutline(i))
                if len(outline) >= 3:
                    regions.append(Region(layer, outline,
                        [points(polygons.CHole(i, j)) for j in range(polygons.HoleCount(i))]))
        return regions

    @staticmethod
    def _point(position):
        point_type = getattr(pcbnew, "VECTOR2I", None) or pcbnew.wxPoint
        return point_type(int(position[0]), int(position[1]))

    def _tick(self, force=False):
        """Refresh the progress window (no-op without one, e.g. in tests)."""
        progress = getattr(self, "_progress", None)
        if progress is None:
            return
        fraction = getattr(self, "_fraction", None)
        message = self._status.format(vias=self._placed_count)
        stages = getattr(self, "_stage_total", 1)
        if stages > 1:
            message = _("Stage {n} of {total}").format(
                n=getattr(self, "_stage_no", 1), total=stages) + ": " + message
        if fraction is not None:
            message += "\n" + _("{percent}% of this stage").format(percent=int(fraction * 100))
            elapsed = time.monotonic() - getattr(self, "_phase_start", time.monotonic())
            # An estimate from the first few percent is noise; show it later.
            if fraction >= 0.1 and elapsed >= 3:
                message += _(", about {seconds} s left").format(
                    seconds=max(1, int(elapsed * (1 - fraction) / fraction)))
        progress.tick(message, fraction, force)

    def _end_progress(self):
        """Close the progress window before any message box is shown."""
        progress = getattr(self, "_progress", None)
        if progress is not None:
            progress.close()
            self._progress = None

    def _set_phase(self, status, fraction=None, new_stage=False):
        if new_stage:
            self._stage_no = getattr(self, "_stage_no", 0) + 1
        self._phase_start = time.monotonic()
        self._status = status
        self._fraction = fraction
        self._tick(force=True)

    def _place_via(self, position):
        """Shared copper/collision checks and bookkeeping for both passes."""
        if getattr(self, "_progress", None) is not None:
            self._tick()
        settings = self.fill_settings
        p = self._point(position)
        layer_set = self.area.GetLayerSet()
        layers = self._copper_layers()
        netcode = self.board.GetNetcodeFromNetname(self.m_cbNet.GetStringSelection())
        if not any(self.area.HitTestFilledArea(layer, p, 0) for layer in layer_set.Seq()):
            return False
        if not self.HasFilledCopperAt(
                p, layers, netcode, settings["diameter"] / 2 * 0.98):
            return False
        via = pcbnew.PCB_VIA(self.board)
        via.SetPosition(p)
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        via.SetNetCode(netcode)
        if hasattr(via, "SetIsFree"):
            via.SetIsFree(True)
        via.SetDrill(settings["drill"] + 2 * self.clearance)
        via.SetWidth(settings["diameter"] + 2 * self.clearance)
        if self.CheckOverlap(via):
            return False
        if self.clearance and not self.CheckClearance(via, self.area, self.clearance):
            return False
        via.SetWidth(settings["diameter"])
        via.SetDrill(settings["drill"])
        self.board.Add(via)
        self.pcb_group.AddItem(via)
        self._placed_count = getattr(self, "_placed_count", 0) + 1
        # The original snapshot omitted vias added during this run.
        self.overlappings.append(via)
        return True

    def _closed_copper_rings(self, min_gap):
        """Smoothed outlines of the filled copper: [(ring, inside_predicate)].

        The raw filled outline is useless as a perimeter: every pad and track
        clearance is a notch in it, so walking it packs vias around each
        obstacle. Closing the copper (grow, then shrink, by half of ``min_gap``)
        bridges every gap narrower than ``min_gap``; what remains is the real
        zone boundary plus large cut-outs such as mounting holes.
        """
        radius = int(min_gap / 2)
        error = max(1, int(pcbnew.FromMM(0.01)))
        rings = []

        def points(chain):
            return [(chain.CPoint(i).x, chain.CPoint(i).y) for i in range(chain.PointCount())]

        for layer in self.area.GetLayerSet().Seq():
            polygons = pcbnew.SHAPE_POLY_SET(self.area.GetFilledPolysList(layer))
            if polygons.OutlineCount() == 0:
                continue
            if radius > 0:
                polygons.Inflate(radius, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, error)
                polygons.Deflate(radius, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, error)
            for i in range(polygons.OutlineCount()):
                outer = points(polygons.COutline(i))
                holes = [points(polygons.CHole(i, j)) for j in range(polygons.HoleCount(i))]
                if len(outer) < 3:
                    continue

                if hasattr(polygons, "Contains"):
                    # C++ point-in-polygon (holes included) is far faster than
                    # scanning thousands of vertices in Python.
                    def inside(point, polygons=polygons, index=i):
                        return polygons.Contains(self._point(point), index)
                else:
                    def inside(point, outer=outer, holes=holes):
                        return point_in_ring(point, outer) and not any(
                            len(h) >= 3 and point_in_ring(point, h) for h in holes)
                rings.append((outer, inside))
                rings.extend((h, inside) for h in holes if len(h) >= 3)
        return rings

    def _perimeter_pass(self):
        """Place vias along the smoothed copper boundary of the zone.

        All rings are walked in the chosen direction (clockwise or
        counter-clockwise on screen). A blocked spot makes the walk slide
        forward instead of leaving a gap in the rhythm. Placed vias are
        remembered so the grid pass can keep its spacing from them.
        """
        settings = self.fill_settings
        step = settings["perimeter_step"]
        shift = settings["diameter"] / 2 + self.clearance + settings["perimeter_inset"]
        clockwise = settings["perimeter_clockwise"]
        count = 0
        # Retry a refused spot slightly deeper inside before sliding on.
        extras = (0, pcbnew.FromMM(0.1), pcbnew.FromMM(0.2),
                  pcbnew.FromMM(0.35), pcbnew.FromMM(0.5))

        def place(point):
            # Several layers (and nearby rings) share one perimeter: keep the
            # contour rhythm instead of stacking a second row of vias.
            if any(math.hypot(point[0] - x, point[1] - y) < step * 0.9
                   for x, y in self.perimeter_vias):
                return False
            if self._place_via(point):
                self.perimeter_vias.append((int(point[0]), int(point[1])))
                return True
            return False

        rings = self._closed_copper_rings(settings["perimeter_min_cutout"])
        lengths = [sum(math.hypot(b[0] - a[0], b[1] - a[1])
                       for a, b in zip(ring, ring[1:] + ring[:1])) for ring, _inside in rings]
        total = sum(lengths) or 1.0
        self._set_phase(_("Perimeter pass: {vias} vias placed"), 0.0)
        done = 0.0
        for (ring, inside), length in zip(rings, lengths):
            def report(local, base=done, share=length):
                self._fraction = min((base + share * local) / total, 1.0)
                self._tick()
            count += walk_contour(oriented_ring(ring, clockwise), step, shift, inside, place,
                                  extra_insets=extras, progress=report)
            done += length
        return count

    def _gap_pass(self):
        """Stage after the grid: put vias into copper areas that stayed empty.

        With "all layers" required, the grid may leave large areas empty; here
        the requirement drops to the outer layers F.Cu and B.Cu (plus one more
        layer if the zone has them), never below the strict pad-on-copper rule.
        Wherever filled copper lies farther than the gap distance from every
        same-net via, the widest such spot is tried first with the usual
        placement rules, so only legal positions are used.
        """
        settings = self.fill_settings
        limit = settings["gap_distance"]
        netcode = self.board.GetNetcodeFromNetname(self.m_cbNet.GetStringSelection())
        self._set_phase(_("Gap fill: preparing positions..."), new_stage=True)
        vias = []
        for item in self.board.GetTracks():
            if isinstance(item, pcbnew.PCB_VIA) and item.GetNetCode() == netcode:
                p = item.GetPosition()
                vias.append((p.x, p.y))
        bbox = self.area.GetBoundingBox()
        # Fine candidate grid: dense enough to find tight spots between
        # obstacles, coarse enough to stay fast.
        fine = max(pcbnew.FromMM(0.3), settings["diameter"] / 2, limit / 8)
        layers = list(self.area.GetLayerSet().Seq())
        candidates = []
        y = bbox.GetTop()
        while y <= bbox.GetBottom():
            x = bbox.GetLeft()
            while x <= bbox.GetRight():
                point = self._point((x, y))
                if any(self.area.HitTestFilledArea(layer, point, 0) for layer in layers):
                    candidates.append((x, y))
                x += fine
            y += fine
            self._tick()
        self._set_phase(_("Gap fill: {vias} vias placed in total"), 0.0)

        def report(fraction):
            self._fraction = fraction
            self._tick()
        self._relaxed_layers = True
        try:
            return fill_gaps(candidates, vias, limit, self._place_via, progress=report)
        finally:
            self._relaxed_layers = False

    def _near_perimeter_via(self, position):
        """True if a grid candidate is closer than the minimum spacing to a
        perimeter via (same normalized metric as the refill pass)."""
        step_x, step_y = self.fill_settings["pitch"]
        # Keep the interior grid a full pitch away from the contour row, so
        # the edge is a single clean line rather than a double row.
        limit = max(self.fill_settings["minimum"], 1.0)
        return any(math.hypot((position[0] - x) / step_x, (position[1] - y) / step_y) < limit
                   for x, y in self.perimeter_vias)

    def _refill(self, origin, stagger):
        settings = self.fill_settings
        index = ViaIndex(settings["pitch"])
        netcode = self.board.GetNetcodeFromNetname(self.m_cbNet.GetStringSelection())
        required_layers = set(self._copper_layers())
        # Build configuration-space obstacles once: positions forbidden to a
        # via center, using the same margins as CheckOverlap. These sections
        # guide candidates; the shared placement routine remains authoritative.
        capsules, boxes = [], []
        radius = settings["diameter"]/2 + self.clearance
        margin = self.safe_margin
        for item in self.overlappings:
            if type(item) is pcbnew.PCB_TRACK and item.GetNetCode() != netcode:
                a,b = item.GetStart(),item.GetEnd()
                capsules.append(((a.x,a.y),(b.x,b.y),
                                 radius+self.clearance+margin+item.GetWidth()/2))
            elif isinstance(item,pcbnew.PCB_VIA) and item.GetNetCode() == netcode:
                p = item.GetPosition()
                capsules.append(((p.x,p.y),(p.x,p.y), settings["drill"]/2 +
                                 self.clearance+item.GetDrillValue()/2+self.min_hole_dist))
            elif type(item) is pcbnew.PAD or isinstance(item,pcbnew.PCB_VIA):
                if not required_layers.intersection(item.GetLayerSet().Seq()):
                    continue
                box = item.GetBoundingBox()
                boxes.append((box.GetLeft()-radius-margin, box.GetTop()-radius-margin,
                              box.GetRight()+radius+margin, box.GetBottom()+radius+margin))
        sections = {}
        def blocked(axis,value):
            key = axis,value
            if key not in sections:
                intervals = [capsule_section(a,b,r,axis,value) for a,b,r in capsules]
                intervals.extend((box[axis],box[axis+2]) for box in boxes
                                 if box[1-axis] <= value <= box[3-axis])
                sections[key] = [interval for interval in intervals if interval is not None]
            return sections[key]
        for via in self.board.GetTracks():
            if not isinstance(via, pcbnew.PCB_VIA) or via.GetNetCode() != netcode:
                continue
            spanned = required_layers.intersection(via.GetLayerSet().Seq())
            point = (via.GetPosition().x, via.GetPosition().y)
            # Every same-net via excludes nearby refill positions. Electrical
            # island coverage is a separate property, never an index filter.
            connects = (not self.m_chkAllCopperLayers.GetValue()
                        or required_layers.issubset(spanned)) and self.HasFilledCopperAt(
                            via.GetPosition(), sorted(spanned), netcode, _via_width(via) / 2)
            touched = [i for i, region in enumerate(self.fill_regions)
                       if connects and region.layer in spanned
                       and region.fits(point, _via_width(via, region.layer) / 2)]
            index.add(point, touched)
        dialog = wx.ProgressDialog(_("Refill islands and gaps"),
            _("Searching for additional via positions..."), parent=self,
            style=wx.PD_APP_MODAL | wx.PD_CAN_ABORT | wx.PD_ELAPSED_TIME)
        try:
            def progress(added, examined):
                keep_going, _skip = dialog.Pulse(_("Additional vias: {vias}\nPositions checked: {checked}").format(vias=added, checked=examined))
                return keep_going
            return refill(self.fill_regions, index, origin, settings["pitch"],
                          settings["diameter"], settings["minimum"], settings["maximum"],
                          self._place_via, stagger=stagger, progress=progress,
                          blocked=blocked)
        finally:
            dialog.Destroy()

    def FillupArea(self):
        """Run the fill with a cancellable progress window."""
        self._placed_count = 0
        self._stage_no = 0
        settings = self.fill_settings
        self._stage_total = ((1 if settings["perimeter"] else 0)
                             + (0 if settings["perimeter_only"] else 1 + (1 if settings["gaps"] else 0)))
        self._status = _("Starting...")
        self._fraction = None
        self._progress = _Progress(self)
        try:
            self._fillup_area()
        except FillCancelled:
            self._progress.close()
            self._progress = None
            wx.MessageBox(_("Stopped. {vias} vias placed so far were kept.").format(
                vias=self._placed_count))
            pcbnew.Refresh()
        finally:
            if self._progress is not None:
                self._progress.close()
                self._progress = None

    def _fillup_area(self):
        """Fills selected area with vias."""

        settings = self.fill_settings
        viasize = settings["diameter"]
        step_x, step_y = settings["pitch"]
        offset_x, offset_y = settings["offset"]
        clearance = settings["clearance"]
        fill_style = self._get_fill_style()
        self.randomize = fill_style == "Randomize"
        stagger = fill_style == "Stagger"
        self.clearance = clearance
        bbox = self.area.GetBoundingBox()
        top = bbox.GetTop()
        bottom = bbox.GetBottom()
        right = bbox.GetRight()
        left = bbox.GetLeft()
        # commit = pcbnew.COMMIT()
        viacount = 0
        self.perimeter_vias = []
        perimeter_count = 0
        if settings["perimeter"]:
            self._set_phase(_("Perimeter pass: analysing copper outline..."), new_stage=True)
            perimeter_count = self._perimeter_pass()
            viacount += perimeter_count
        
        if settings["perimeter_only"]:
            self._end_progress()
            wx.MessageBox(_("Perimeter vias: %d") % perimeter_count if perimeter_count
                          else _("No vias implanted!"))
            pcbnew.Refresh()
            return

        # Bug fix 1: Shrink effective bounding box by via radius on all sides
        via_r = viasize // 2
        eff_left = left + via_r
        eff_right = right - via_r
        eff_top = top + via_r
        eff_bottom = bottom - via_r
        
        # Bug fix 2: Correct grid start point calculation
        # Find first grid point that is >= eff_left
        faza_x = (eff_left + offset_x) % step_x
        x_start = eff_left if faza_x == 0 else eff_left + (step_x - faza_x)
        
        # Find first grid point that is >= eff_top
        faza_y = (eff_top + offset_y) % step_y
        y_start = eff_top if faza_y == 0 else eff_top + (step_y - faza_y)

        # Collect the grid points that fall on copper first: the progress bar
        # then measures real work (empty bounding-box area costs almost nothing
        # and used to make the time estimate jump around).
        self._set_phase(_("Grid fill: preparing positions..."), new_stage=True)
        layers = list(self.area.GetLayerSet().Seq())
        candidates = []
        y = y_start
        row_index = 0
        while y <= eff_bottom:
            # Offset every other row by half the horizontal spacing (stagger).
            x = x_start + (step_x // 2 if stagger and row_index % 2 == 1 else 0)
            while x <= eff_right:
                if self.randomize:
                    xp = x + random.uniform(-1, 1) * step_x / 5
                    yp = y + random.uniform(-1, 1) * step_y / 5
                else:
                    xp, yp = x, y
                point = self._point((xp, yp))
                if any(self.area.HitTestFilledArea(layer, point, 0) for layer in layers):
                    candidates.append((xp, yp))
                x += step_x
            y += step_y
            row_index += 1
            self._tick()

        self._set_phase(_("Grid fill: {vias} vias placed in total"), 0.0)
        total = max(1, len(candidates))
        for index, (xp, yp) in enumerate(candidates):
            self._fraction = index / total
            self._tick()
            if self._near_perimeter_via((xp, yp)):
                continue
            if self._place_via((xp, yp)):
                viacount += 1

        gap_count = self._gap_pass() if settings["gaps"] else 0
        viacount += gap_count
        self._end_progress()
        if gap_count and not settings["adaptive"]:
            wx.MessageBox(_("Perimeter vias: {perimeter}\nGrid vias: {grid}\nGap vias: {gaps}").format(
                perimeter=perimeter_count, grid=viacount - perimeter_count - gap_count, gaps=gap_count))
        elif settings["perimeter"] and not settings["adaptive"]:
            wx.MessageBox(_("Perimeter vias: {perimeter}\nGrid vias: {grid}").format(
                perimeter=perimeter_count, grid=viacount - perimeter_count))
        elif settings["adaptive"]:
            result = self._refill((x_start, y_start), stagger)
            message = (_("Gap vias: {gaps}\n").format(gaps=gap_count) if gap_count else "") + _("Grid vias: {grid}\nAdditional vias: {extra}\nUnserved copper islands (per layer): {unserved}").format(
                grid=viacount - perimeter_count - gap_count, extra=result.added, unserved=result.unserved)
            if result.limited:
                message += "\n" + _("Search limit reached. Partial results kept; some areas may remain unfilled.")
            if result.cancelled:
                message += "\n" + _("Refill stopped. Vias already placed have been kept.")
            wx.MessageBox(message)
        elif viacount > 0:
            wx.MessageBox(_("Implanted: %d vias!") % viacount)
        else:
            wx.MessageBox(_("No vias implanted!"))
        pcbnew.Refresh()

    def onProcessAction(self, event):
        """Manage main button (Ok) click event."""
        try:
            self._read_fill_settings()
        except (ValueError, OverflowError):
            wx.MessageBox(_("Enter positive spacing and via sizes, drill smaller than diameter, non-negative clearance, and distance limits with 0 < minimum <= 100 <= maximum."))
            return
        if self.fill_settings["adaptive"] or self.fill_settings["perimeter"]:
            try:
                self.fill_regions = self._filled_regions()
            except (AttributeError, TypeError, RuntimeError):
                wx.MessageBox(_("This KiCad version cannot read filled copper polygons. Disable refill and perimeter pass to use the regular grid."))
                return
            if not self.fill_regions:
                wx.MessageBox(_("Fill the selected copper zone before using refill or the perimeter pass."))
                return
        zone_name = self.area.GetZoneName()
        if zone_name == "":
            for i in range(1000):
                candidate_name = f"stitch_zone_{i}"
                if candidate_name not in self.config.keys():
                    zone_name = candidate_name
                    break
            else:
                wx.LogError(
                    "Tried 1000 different names and all were taken. Please give a name to the zone."
                )
                self.Destroy()
                return
            self.area.SetZoneName(zone_name)

        # Keep the group name synchronized with the final zone name
        self.viagroupname = __viagroupname_base__ + zone_name

        config = {
            "HSpacing": self.m_txtHSpacing.GetValue(),
            "VSpacing": self.m_txtVSpacing.GetValue(),
            "HOffset": self.m_txtHOffset.GetValue(),
            "VOffset": self.m_txtVOffset.GetValue(),
            "Clearance": self.m_txtClearance.GetValue(),
            "FillStyle": self._get_fill_style(),
            "RequireAllCopperLayers": self.m_chkAllCopperLayers.GetValue(),
            "PerimeterFirst": self.m_chkPerimeter.GetValue(),
            "PerimeterStep": self.m_txtPerimeterStep.GetValue(),
            "PerimeterInset": self.m_txtPerimeterInset.GetValue(),
            "PerimeterOnly": self.m_chkPerimeterOnly.GetValue(),
            "FillGaps": self.m_chkFillGaps.GetValue(),
            "GapDistance": self.m_txtGapDistance.GetValue(),
            "PerimeterMinCutout": self.m_txtPerimeterCutout.GetValue(),
            "PerimeterDirection": ("Clockwise" if self.m_cbPerimeterDirection.GetSelection() == 0
                                   else "Counterclockwise"),
            "AdaptiveFill": self.m_chkAdaptiveFill.GetValue(),
            "MinSpacingPercent": self.m_txtMinSpacing.GetValue(),
            "MaxSpacingPercent": self.m_txtMaxSpacing.GetValue(),
        }

        if self.config_textbox is None:
            self.config = {__plugin_config_key__: __version__}
            title_block = pcbnew.PCB_TEXT(self.board)
            title_block.SetLayer(self.config_layer)

            if hasattr(pcbnew, "GR_TEXT_HJUSTIFY_LEFT"):
                title_block.SetHorizJustify(pcbnew.GR_TEXT_HJUSTIFY_LEFT)
            else:
                if hasattr(pcbnew, "GR_TEXT_H_ALIGN_LEFT"):
                    title_block.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)

            if hasattr(pcbnew, "GR_TEXT_VJUSTIFY_TOP"):
                title_block.SetVertJustify(pcbnew.GR_TEXT_VJUSTIFY_TOP)
            else:
                if hasattr(pcbnew, "GR_TEXT_V_ALIGN_TOP"):
                    title_block.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_TOP)

            title_block.SetVisible(False)
            self.config_textbox = title_block
            self.board.Add(title_block)
        self.config[zone_name] = config

        self.config_textbox.SetText(json.dumps(self.config, indent=2))

        # Get overlapping items
        self.GetOverlappingItems()

        # Search trough groups
        for group in self.board.Groups():
            if group.GetName() == self.viagroupname:
                self.pcb_group = group

        if self.pcb_group is None:
            self.pcb_group = pcbnew.PCB_GROUP(None)
            self.pcb_group.SetName(self.viagroupname)
            self.board.Add(self.pcb_group)

        self.FillupArea()
        self.Destroy()

    def onClearAction(self, event):
        """Manage clear vias button (Clear) click event."""

        self.ClearArea()
        self.Destroy()

    def onCloseWindow(self, event):
        """Manage Close button click event."""

        self.Destroy()

    def GetStandardLayerName(self, layerid):
        if hasattr(pcbnew, "BOARD_GetStandardLayerName"):
            layer_name = pcbnew.BOARD_GetStandardLayerName(layerid)
        else:
            layer_name = self.board.GetStandardLayerName(layerid)

        return layer_name

    def getConfigLayer(self):
        self.config_layer = 0
        user_layer = 0
        for i in range(
            pcbnew.PCBNEW_LAYER_ID_START,
            pcbnew.PCBNEW_LAYER_ID_START + pcbnew.PCB_LAYER_ID_COUNT,
        ):
            if __plugin_config_layer_name__ == self.GetStandardLayerName(i):
                self.config_layer = i
                break
            if "User.9" == self.GetStandardLayerName(i):
                user_layer = i
        else:
            self.config_layer = user_layer
            self.board.SetLayerName(self.config_layer, __plugin_config_layer_name__)


def InitViaStitcherDialog(board):
    """Initalize dialog."""

    dlg = ViaStitcherDialog(board)
    if dlg.initialized:
        dlg.Show(True)
    return dlg


class aVector:
    def __init__(self, point: [pcbnew.wxPoint, list]):
        if isinstance(point, pcbnew.wxPoint):
            self.x = float(point.x)
            self.y = float(point.y)
        elif isinstance(point, list):
            self.x = point[0]
            self.y = point[1]

    def __sub__(self, other: pcbnew.wxPoint):
        return aVector([self.x - float(other.x), self.y - float(other.y)])

    def __mul__(self, other):
        return aVector([self.x * float(other), self.y * float(other)])

    def __add__(self, other):
        return aVector([self.x + float(other.x), self.y + float(other.y)])

    def __truediv__(self, other):
        return aVector([self.x / other, self.y / other])

    @staticmethod
    def norm(vector):
        return sqrt(pow(vector.x, 2) + pow(vector.y, 2))

    @staticmethod
    def dot(vector1, vector2):
        return vector1.x * vector2.x + vector1.y * vector2.y


# Given a line with coordinates 'start' and 'end' and the
# coordinates of a point 'point' the proc returns the shortest
# distance from pnt to the line and the coordinates of the
# nearest point on the line.
#
# 1  Convert the line segment to a vector ('line_vec').
# 2  Create a vector connecting start to pnt ('pnt_vec').
# 3  Find the length of the line vector ('line_len').
# 4  Convert line_vec to a unit vector ('line_unitvec').
# 5  Scale pnt_vec by line_len ('pnt_vec_scaled').
# 6  Get the dot product of line_unitvec and pnt_vec_scaled ('t').
# 7  Ensure t is in the range 0 to 1.
# 8  Use t to get the nearest location on the line to the end
#    of vector pnt_vec_scaled ('nearest').
# 9  Calculate the distance from nearest to pnt_vec_scaled.
# 10 Translate nearest back to the start/end line.
# Malcolm Kesson 16 Dec 2012


def pnt2line(point: pcbnew.wxPoint, start: pcbnew.wxPoint, end: pcbnew.wxPoint):
    pnt = vector([point.x, point.y])
    strt = vector([start.x, start.y])
    nd = vector([end.x, end.y])
    line_vec = nd - strt
    pnt_vec = pnt - strt
    line_len = norm(line_vec)

    # --- ANTI CRASH ---
    if line_len < 0.0001:
        dist = norm(pnt_vec)
        return dist, strt
    # --- END PATCH ---

    line_unitvec = line_vec / line_len
    pnt_vec_scaled = pnt_vec / line_len
    t = dot(line_unitvec, pnt_vec_scaled)
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    nearest = line_vec * t
    dist = norm(pnt_vec - nearest)
    nearest = nearest + strt
    return dist, nearest


norm = aVector.norm
vector = aVector
dot = aVector.dot
if numpy_available:
    norm = np.linalg.norm
    vector = np.array
    dot = np.dot
