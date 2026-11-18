# -*- coding: utf-8 -*-

###########################################################################
## Python code generated with wxFormBuilder (version 4.2.1-0-g80c4cb6)
## http://www.wxformbuilder.org/
##
## PLEASE DO *NOT* EDIT THIS FILE!
###########################################################################

import wx
import wx.xrc

import gettext
_ = gettext.gettext

###########################################################################
## Class viastitcher_gui
###########################################################################

class viastitcher_gui ( wx.Dialog ):

	def __init__( self, parent ):
		wx.Dialog.__init__ ( self, parent, id = wx.ID_ANY, title = _(u"Via Stitcher"), pos = wx.DefaultPosition, size = wx.Size( -1,-1 ), style = wx.DEFAULT_DIALOG_STYLE )

		self.SetSizeHints( wx.DefaultSize, wx.DefaultSize )

		bMainSizer = wx.BoxSizer( wx.VERTICAL )

		fgSizer1 = wx.FlexGridSizer( 0, 4, 0, 0 )
		fgSizer1.AddGrowableCol( 0 )
		fgSizer1.SetFlexibleDirection( wx.BOTH )
		fgSizer1.SetNonFlexibleGrowMode( wx.FLEX_GROWMODE_SPECIFIED )

		self.m_lblStyle = wx.StaticText( self, wx.ID_ANY, _(u"Style"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblStyle.Wrap( -1 )

		fgSizer1.Add( self.m_lblStyle, 0, wx.ALL|wx.EXPAND, 5 )

		m_cbFillStyleChoices = [ _(u"Standard"), _(u"Stagger"), _(u"Randomize") ]
		self.m_cbFillStyle = wx.ComboBox( self, wx.ID_ANY, _(u"Standard"), wx.DefaultPosition, wx.DefaultSize, m_cbFillStyleChoices, wx.CB_READONLY )
		fgSizer1.Add( self.m_cbFillStyle, 0, wx.ALL|wx.EXPAND, 5 )


		fgSizer1.Add( ( 0, 0), 1, wx.EXPAND, 5 )


		fgSizer1.Add( ( 0, 0), 1, wx.EXPAND, 5 )

		self.m_lblNetName = wx.StaticText( self, wx.ID_ANY, _(u"Net name"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblNetName.Wrap( -1 )

		fgSizer1.Add( self.m_lblNetName, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALIGN_LEFT|wx.ALL|wx.EXPAND, 5 )

		m_cbNetChoices = []
		self.m_cbNet = wx.ComboBox( self, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.DefaultSize, m_cbNetChoices, wx.CB_DROPDOWN|wx.CB_READONLY|wx.CB_SORT )
		fgSizer1.Add( self.m_cbNet, 0, wx.ALL|wx.EXPAND, 5 )


		fgSizer1.Add( ( 0, 0), 1, wx.EXPAND, 5 )


		fgSizer1.Add( ( 0, 0), 1, wx.EXPAND, 5 )

		self.m_lblViaPreset = wx.StaticText( self, wx.ID_ANY, _(u"Via preset"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblViaPreset.Wrap( -1 )

		fgSizer1.Add( self.m_lblViaPreset, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		m_cbViaPresetChoices = [ _(u"Custom") ]
		self.m_cbViaPreset = wx.ComboBox( self, wx.ID_ANY, _(u"Custom"), wx.DefaultPosition, wx.DefaultSize, m_cbViaPresetChoices, wx.CB_READONLY )
		self.m_cbViaPreset.SetToolTip( _(u"Via size / drill pairs defined in Board Setup.") )

		fgSizer1.Add( self.m_cbViaPreset, 0, wx.ALL|wx.EXPAND, 5 )


		fgSizer1.Add( ( 0, 0), 1, wx.EXPAND, 5 )


		fgSizer1.Add( ( 0, 0), 1, wx.EXPAND, 5 )

		self.m_lblViaParams = wx.StaticText( self, wx.ID_ANY, _(u"Size / drill"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblViaParams.Wrap( -1 )

		fgSizer1.Add( self.m_lblViaParams, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_txtViaSize = wx.TextCtrl( self, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtViaSize.SetMinSize( wx.Size( 120,-1 ) )

		fgSizer1.Add( self.m_txtViaSize, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_txtViaDrillSize = wx.TextCtrl( self, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtViaDrillSize.SetMinSize( wx.Size( 120,-1 ) )

		fgSizer1.Add( self.m_txtViaDrillSize, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_lblUnit1 = wx.StaticText( self, wx.ID_ANY, _(u"mm"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblUnit1.Wrap( -1 )

		fgSizer1.Add( self.m_lblUnit1, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_lblSpacing = wx.StaticText( self, wx.ID_ANY, _(u"Spacing (V/H)"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblSpacing.Wrap( -1 )

		fgSizer1.Add( self.m_lblSpacing, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_txtVSpacing = wx.TextCtrl( self, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtVSpacing.SetMinSize( wx.Size( 120,-1 ) )

		fgSizer1.Add( self.m_txtVSpacing, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_txtHSpacing = wx.TextCtrl( self, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtHSpacing.SetMinSize( wx.Size( 120,-1 ) )

		fgSizer1.Add( self.m_txtHSpacing, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_lblUnit2 = wx.StaticText( self, wx.ID_ANY, _(u"mm"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblUnit2.Wrap( -1 )

		fgSizer1.Add( self.m_lblUnit2, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_lblOffset = wx.StaticText( self, wx.ID_ANY, _(u"Offset (V/H)"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblOffset.Wrap( -1 )

		fgSizer1.Add( self.m_lblOffset, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_txtVOffset = wx.TextCtrl( self, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtVOffset.SetMinSize( wx.Size( 120,-1 ) )

		fgSizer1.Add( self.m_txtVOffset, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_txtHOffset = wx.TextCtrl( self, wx.ID_ANY, wx.EmptyString, wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtHOffset.SetMinSize( wx.Size( 120,-1 ) )

		fgSizer1.Add( self.m_txtHOffset, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_lblUnit3 = wx.StaticText( self, wx.ID_ANY, _(u"mm"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblUnit3.Wrap( -1 )

		fgSizer1.Add( self.m_lblUnit3, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_lblClearance = wx.StaticText( self, wx.ID_ANY, _(u"Clearance"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblClearance.Wrap( -1 )

		fgSizer1.Add( self.m_lblClearance, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )

		self.m_txtClearance = wx.TextCtrl( self, wx.ID_ANY, _(u"0"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtClearance.SetMinSize( wx.Size( 120,-1 ) )

		fgSizer1.Add( self.m_txtClearance, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALL|wx.EXPAND, 5 )


		fgSizer1.Add( ( 0, 0), 1, wx.EXPAND, 5 )

		self.m_lblUnit4 = wx.StaticText( self, wx.ID_ANY, _(u"mm"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblUnit4.Wrap( -1 )

		fgSizer1.Add( self.m_lblUnit4, 0, wx.ALL|wx.EXPAND, 5 )


		bMainSizer.Add( fgSizer1, 1, wx.EXPAND, 5 )

		self.m_sline1 = wx.StaticLine( self, wx.ID_ANY, wx.DefaultPosition, wx.DefaultSize, wx.LI_HORIZONTAL )
		bMainSizer.Add( self.m_sline1, 0, wx.EXPAND |wx.ALL, 5 )

		bSizer1 = wx.BoxSizer( wx.VERTICAL )

		self.m_chkPerimeter = wx.CheckBox( self, wx.ID_ANY, _(u"Perimeter pass first, then fill"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_chkPerimeter.SetToolTip( _(u"First place vias along the zone contour with the given step, then fill the interior using the selected style and rules.") )

		bSizer1.Add( self.m_chkPerimeter, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_chkPerimeterOnly = wx.CheckBox( self, wx.ID_ANY, _(u"Perimeter only (skip interior fill)"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_chkPerimeterOnly.Enable( False )
		self.m_chkPerimeterOnly.SetToolTip( _(u"Place only the contour vias; the grid and the island refill are not run.") )

		bSizer1.Add( self.m_chkPerimeterOnly, 0, wx.ALL|wx.EXPAND, 5 )

		fgPerimeter = wx.FlexGridSizer( 0, 3, 0, 0 )
		fgPerimeter.AddGrowableCol( 1 )
		fgPerimeter.AddGrowableCol( 2 )
		fgPerimeter.SetFlexibleDirection( wx.BOTH )
		fgPerimeter.SetNonFlexibleGrowMode( wx.FLEX_GROWMODE_SPECIFIED )

		self.m_lblPerimeter = wx.StaticText( self, wx.ID_ANY, _(u"Perimeter step / inset"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblPerimeter.Wrap( -1 )

		fgPerimeter.Add( self.m_lblPerimeter, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_txtPerimeterStep = wx.TextCtrl( self, wx.ID_ANY, _(u"2"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtPerimeterStep.Enable( False )
		self.m_txtPerimeterStep.SetToolTip( _(u"Distance between vias along the contour.") )
		self.m_txtPerimeterStep.SetMinSize( wx.Size( 120,-1 ) )

		fgPerimeter.Add( self.m_txtPerimeterStep, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_txtPerimeterInset = wx.TextCtrl( self, wx.ID_ANY, _(u"0"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtPerimeterInset.Enable( False )
		self.m_txtPerimeterInset.SetToolTip( _(u"Extra distance from the copper edge to the via edge (0 = as close as the copper allows).") )
		self.m_txtPerimeterInset.SetMinSize( wx.Size( 120,-1 ) )

		fgPerimeter.Add( self.m_txtPerimeterInset, 0, wx.ALL|wx.EXPAND, 5 )


		self.m_lblPerimeterDirection = wx.StaticText( self, wx.ID_ANY, _(u"Perimeter direction"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblPerimeterDirection.Wrap( -1 )

		fgPerimeter.Add( self.m_lblPerimeterDirection, 0, wx.ALL|wx.EXPAND, 5 )

		m_cbPerimeterDirectionChoices = [ _(u"Clockwise"), _(u"Counterclockwise") ]
		self.m_cbPerimeterDirection = wx.ComboBox( self, wx.ID_ANY, _(u"Clockwise"), wx.DefaultPosition, wx.DefaultSize, m_cbPerimeterDirectionChoices, wx.CB_READONLY )
		self.m_cbPerimeterDirection.Enable( False )
		fgPerimeter.Add( self.m_cbPerimeterDirection, 0, wx.ALL|wx.EXPAND, 5 )

		fgPerimeter.Add( ( 0, 0), 1, wx.EXPAND, 5 )

		self.m_lblPerimeterCutout = wx.StaticText( self, wx.ID_ANY, _(u"Min. cut-out size"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblPerimeterCutout.Wrap( -1 )

		fgPerimeter.Add( self.m_lblPerimeterCutout, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_txtPerimeterCutout = wx.TextCtrl( self, wx.ID_ANY, _(u"5"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtPerimeterCutout.Enable( False )
		self.m_txtPerimeterCutout.SetToolTip( _(u"Gaps and cut-outs narrower than this (pad and track clearances) are bridged; the contour only follows larger ones such as mounting holes. 0 = follow every notch.") )
		self.m_txtPerimeterCutout.SetMinSize( wx.Size( 120,-1 ) )

		fgPerimeter.Add( self.m_txtPerimeterCutout, 0, wx.ALL|wx.EXPAND, 5 )

		fgPerimeter.Add( ( 0, 0), 1, wx.EXPAND, 5 )

		bSizer1.Add( fgPerimeter, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_chkFillGaps = wx.CheckBox( self, wx.ID_ANY, _(u"Fill remaining gaps (after the grid)"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_chkFillGaps.SetValue(True)
		self.m_chkFillGaps.SetToolTip( _(u"Extra stage: add vias wherever filled copper is farther than the distance below from every via of the net and a legal position exists.") )

		bSizer1.Add( self.m_chkFillGaps, 0, wx.ALL|wx.EXPAND, 5 )

		fgGaps = wx.FlexGridSizer( 0, 2, 0, 0 )
		fgGaps.AddGrowableCol( 1 )
		fgGaps.SetFlexibleDirection( wx.BOTH )
		fgGaps.SetNonFlexibleGrowMode( wx.FLEX_GROWMODE_SPECIFIED )

		self.m_lblGapDistance = wx.StaticText( self, wx.ID_ANY, _(u"Max. distance to nearest via"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblGapDistance.Wrap( -1 )

		fgGaps.Add( self.m_lblGapDistance, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_txtGapDistance = wx.TextCtrl( self, wx.ID_ANY, _(u"3"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtGapDistance.SetToolTip( _(u"Copper spots farther than this from any via of the net get an extra via.") )
		self.m_txtGapDistance.SetMinSize( wx.Size( 120,-1 ) )

		fgGaps.Add( self.m_txtGapDistance, 0, wx.ALL|wx.EXPAND, 5 )

		bSizer1.Add( fgGaps, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_chkAdaptiveFill = wx.CheckBox( self, wx.ID_ANY, _(u"Refill islands and gaps"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_chkAdaptiveFill.SetToolTip( _(u"After the grid pass, try nearby positions in unserved copper islands and gaps.") )

		bSizer1.Add( self.m_chkAdaptiveFill, 0, wx.ALL|wx.EXPAND, 5 )

		fgAdaptive = wx.FlexGridSizer( 0, 3, 0, 0 )
		fgAdaptive.AddGrowableCol( 1 )
		fgAdaptive.AddGrowableCol( 2 )
		fgAdaptive.SetFlexibleDirection( wx.BOTH )
		fgAdaptive.SetNonFlexibleGrowMode( wx.FLEX_GROWMODE_SPECIFIED )

		self.m_lblAdaptiveLimits = wx.StaticText( self, wx.ID_ANY, _(u"Refill spacing (min/max %)"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_lblAdaptiveLimits.Wrap( -1 )

		fgAdaptive.Add( self.m_lblAdaptiveLimits, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_txtMinSpacing = wx.TextCtrl( self, wx.ID_ANY, _(u"80"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtMinSpacing.Enable( False )
		self.m_txtMinSpacing.SetToolTip( _(u"Percent of the horizontal and vertical grid spacing. Limits must include 100%.") )
		self.m_txtMinSpacing.SetMinSize( wx.Size( 120,-1 ) )

		fgAdaptive.Add( self.m_txtMinSpacing, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_txtMaxSpacing = wx.TextCtrl( self, wx.ID_ANY, _(u"150"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_txtMaxSpacing.Enable( False )
		self.m_txtMaxSpacing.SetToolTip( _(u"Percent of the horizontal and vertical grid spacing. Limits must include 100%.") )
		self.m_txtMaxSpacing.SetMinSize( wx.Size( 120,-1 ) )

		fgAdaptive.Add( self.m_txtMaxSpacing, 0, wx.ALL|wx.EXPAND, 5 )


		bSizer1.Add( fgAdaptive, 0, wx.ALL|wx.EXPAND, 5 )

		self.m_chkAllCopperLayers = wx.CheckBox( self, wx.ID_ANY, _(u"Require copper connection on all layers (off: outer layers F.Cu and B.Cu)"), wx.DefaultPosition, wx.DefaultSize, 0 )
		bSizer1.Add( self.m_chkAllCopperLayers, 0, wx.ALIGN_CENTER_HORIZONTAL|wx.ALIGN_LEFT|wx.ALL|wx.EXPAND|wx.LEFT, 5 )

		self.m_chkClearOwn = wx.CheckBox( self, wx.ID_ANY, _(u"Clear only plugin placed vias"), wx.DefaultPosition, wx.DefaultSize, 0 )
		self.m_chkClearOwn.SetValue(True)
		bSizer1.Add( self.m_chkClearOwn, 0, wx.ALIGN_CENTER_VERTICAL|wx.ALIGN_LEFT|wx.ALL|wx.EXPAND|wx.LEFT, 5 )


		bMainSizer.Add( bSizer1, 0, wx.EXPAND, 5 )

		self.m_sline2 = wx.StaticLine( self, wx.ID_ANY, wx.DefaultPosition, wx.DefaultSize, wx.LI_HORIZONTAL )
		bMainSizer.Add( self.m_sline2, 0, wx.EXPAND |wx.ALL, 5 )

		bSizer2 = wx.BoxSizer( wx.HORIZONTAL )

		self.m_btnOk = wx.Button( self, wx.ID_ANY, _(u"&Ok"), wx.DefaultPosition, wx.DefaultSize, 0 )

		self.m_btnOk.SetDefault()
		bSizer2.Add( self.m_btnOk, 0, wx.ALIGN_CENTER|wx.ALIGN_CENTER_VERTICAL|wx.ALL, 5 )

		self.m_btnCancel = wx.Button( self, wx.ID_ANY, _(u"&Cancel"), wx.DefaultPosition, wx.DefaultSize, 0 )
		bSizer2.Add( self.m_btnCancel, 0, wx.ALIGN_CENTER|wx.ALIGN_CENTER_VERTICAL|wx.ALL, 5 )

		self.m_btnClear = wx.Button( self, wx.ID_ANY, _(u"C&lear"), wx.DefaultPosition, wx.DefaultSize, 0 )
		bSizer2.Add( self.m_btnClear, 0, wx.ALIGN_CENTER|wx.ALIGN_CENTER_VERTICAL|wx.ALL, 5 )


		bMainSizer.Add( bSizer2, 0, wx.ALIGN_CENTER_HORIZONTAL|wx.ALIGN_CENTER_VERTICAL, 5 )


		self.SetSizer( bMainSizer )
		self.Layout()
		bMainSizer.Fit( self )

		self.Centre( wx.BOTH )

	def __del__( self ):
		pass


