object SaveBasicListingOptionsForm: TSaveBasicListingOptionsForm
  Left = 235
  Top = 253
  BorderIcons = []
  BorderStyle = bsToolWindow
  Caption = 'BASIC Listing Settings'
  ClientHeight = 278
  ClientWidth = 280
  Color = clBtnFace
  Font.Charset = DEFAULT_CHARSET
  Font.Color = clWindowText
  Font.Height = -11
  Font.Name = 'MS Sans Serif'
  Font.Style = []
  FormStyle = fsStayOnTop
  Icon.Data = {
    0000010002002020100000000000E80200002600000010101000000000002801
    00000E0300002800000020000000400000000100040000000000800200000000
    0000000000000000000000000000000000000000800000800000008080008000
    0000800080008080000080808000C0C0C0000000FF0000FF000000FFFF00FF00
    0000FF00FF00FFFF0000FFFFFF00000000000000000000000000000000007777
    7777777777777777777777777777000000000000000000000000000000000000
    0000000000000000000000000000000070070070070070070070070070000000
    7007007007007007007007007000000000000000000000000000000000000000
    0700700700700700700700700700000007007007007007007007007007000000
    0000000000000000000000000000000070070070070070070070070070000000
    7007007007007007007007007000000000000000000000000000000000000007
    0070070070070070070070070000000700700700700700700700700700000000
    0000000000000000000000000000000000000000000000000000000000000777
    7777777777777777777777777770000000000000000000000000000000000099
    9919091999090000000000000000000900019109090900000000000000000000
    9001910191190000000000000000009999190919990900000000000000000000
    0000000000000000000000000000000000000000000000000000000000000000
    0000000000000000000000000000000000000000000000000000000000000770
    7077777777700000000000000000077777777070777700000000000000000000
    0000000000000000000000000000000000000000000000000000000000000000
    0000000000000000000000000000FFFFFFFF0000000000000000000000000000
    0000000000000000000000000000000000000000000000000000000000000000
    0000000000000000000000000000000000000000000000000000000000000000
    0000000000000000000000000000000000000000000000000000000000000000
    000000000000FFFFFFFFFFFFFFFF280000001000000020000000010004000000
    0000C00000000000000000000000000000000000000000000000000080000080
    00000080800080000000800080008080000080808000C0C0C0000000FF0000FF
    000000FFFF00FF000000FF00FF00FFFF0000FFFFFF0077777777777777770000
    000000000000088878878878878000F7FF7FF7FF7FF00088788788788780F7FF
    7FF7FF7FF0000000000000000000077777777777777000000000000000000999
    0999900000000090909090000000099909999000000000000000000000000000
    0000000000007777777700000000000000000000000000000000000000000000
    0000000000000000000000000000000000000000000000000000000000000000
    000000000000000000000000000000000000FFFF0000}
  OldCreateOrder = False
  Scaled = False
  PixelsPerInch = 96
  TextHeight = 13
  object btnOK: TButton
    Left = 106
    Top = 244
    Width = 68
    Height = 25
    Caption = 'OK'
    ModalResult = 1
    TabOrder = 0
  end
  object GroupBoxSaveOptions: TGroupBox
    Left = 8
    Top = 8
    Width = 264
    Height = 169
    Caption = 'Save Options'
    TabOrder = 1
    object cboOutputFullWidthLineNumbers: TCheckBox
      Left = 8
      Top = 144
      Width = 244
      Height = 17
      Alignment = taLeftJustify
      Caption = 'Output line numbers above 9999 using 5 digits'
      TabOrder = 5
    end
    object cboOutputRemTokensAsCharacterCodes: TCheckBox
      Left = 8
      Top = 24
      Width = 244
      Height = 17
      Alignment = taLeftJustify
      Caption = 'Output tokens in REMs as character codes'
      TabOrder = 0
    end
    object cboOutputNonAsciiAsCharacterCodes: TCheckBox
      Left = 8
      Top = 72
      Width = 244
      Height = 17
      Alignment = taLeftJustify
      Caption = 'Output non-ASCII symbols as character codes'
      TabOrder = 2
    end
    object cboOutputStringTokensAsCharacterCodes: TCheckBox
      Left = 8
      Top = 48
      Width = 244
      Height = 17
      Alignment = taLeftJustify
      Caption = 'Output tokens in strings as character codes'
      TabOrder = 1
    end
    object cboLimitLineLengths: TCheckBox
      Left = 8
      Top = 96
      Width = 244
      Height = 17
      Alignment = taLeftJustify
      Caption = 'Output continuation markers to split long lines'
      TabOrder = 3
    end
    object cboOutputVariableNamesInLowercase: TCheckBox
      Left = 8
      Top = 120
      Width = 244
      Height = 17
      Alignment = taLeftJustify
      Caption = 'Output the names of variables in lowercase'
      TabOrder = 4
    end
  end
  object GroupBoxDisplayOptions: TGroupBox
    Left = 8
    Top = 184
    Width = 264
    Height = 49
    Caption = 'Display Options'
    TabOrder = 2
    object LabelTextScaling: TLabel
      Left = 8
      Top = 24
      Width = 87
      Height = 13
      Caption = 'BASIC text scaling'
    end
    object cboTextScaling: TComboBox
      Left = 196
      Top = 18
      Width = 57
      Height = 21
      DropDownCount = 2
      ItemHeight = 13
      TabOrder = 0
      Text = '100%'
      Items.Strings = (
        '100%'
        '200%')
    end
  end
end
