const
  DlcBase = 'https://raw.githubusercontent.com/Kotyarkich/Kitty-Memory-Leap/main/dlc-catalog/';
  DlcAlphabet = 'abcdefghijklmnopqrstuvwxyz0123456789-';

type
  TDlcEntry = record
    FileName, Digest, Title, Endpoint: String;
    Minimum: Int64;
  end;

var
  DlcEntries: array of TDlcEntry;
  DlcList: TNewCheckListBox;
  DlcLabel: TNewStaticText;
  DlcKeyPages: array of TInputQueryWizardPage;
  DlcCatalogLoaded: Boolean;

function SafeField(const Value, Alphabet: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  if Value = '' then Exit;
  for I := 1 to Length(Value) do
    if Pos(Value[I], Alphabet) = 0 then Exit;
  Result := True;
end;

function DownloadURL(const Value: String): Boolean;
begin
  Result := (Length(Value) > 9) and (Length(Value) <= 4096) and
    (Copy(Value, 1, 8) = 'https://') and
    (Pos(#10, Value) = 0) and (Pos(#13, Value) = 0) and (Pos(' ', Value) = 0);
end;

procedure InitializeDlc;
var
  GameList: TNewCheckListBox;
begin
  GameList := WizardForm.ComponentsList;
  DlcList := TNewCheckListBox.Create(WizardForm);
  DlcList.Parent := GameList.Parent;
  DlcList.SetBounds(GameList.Left, GameList.Top + ScaleY(63), GameList.Width,
    GameList.Height - ScaleY(63));
  DlcList.Visible := False;
  DlcLabel := TNewStaticText.Create(WizardForm);
  DlcLabel.Parent := GameList.Parent;
  DlcLabel.SetBounds(GameList.Left, GameList.Top + ScaleY(45), GameList.Width, ScaleY(18));
  DlcLabel.Visible := False;
  GameList.Height := ScaleY(39);
end;

procedure LoadDlcCatalog;
var
  Data: AnsiString;
  Rows, Fields: TArrayOfString;
  Entry: TDlcEntry;
  I, J, N, AfterPage: Integer;
  Name, Title: String;
begin
  if DlcCatalogLoaded then Exit;
  DlcCatalogLoaded := True;
  DlcLabel.Visible := True;
  try
    DownloadTemporaryFile(DlcBase + 'catalog.txt', 'kitty-dlc-catalog.txt', '', nil);
    if not LoadStringFromFile(ExpandConstant('{tmp}\kitty-dlc-catalog.txt'), Data) or
       (Length(Data) > 8192) then RaiseException(CustomMessage('InvalidDlcCatalog'));
    if not LoadStringsFromFile(ExpandConstant('{tmp}\kitty-dlc-catalog.txt'), Rows) then RaiseException(CustomMessage('InvalidDlcCatalog'));
    for I := 0 to GetArrayLength(Rows) - 1 do begin
      Rows[I] := Trim(Rows[I]);
      if (Rows[I] = '') or (Copy(Rows[I], 1, 1) = '#') then Continue;
      Fields := StringSplit(Rows[I], ['|'], stAll);
      if (GetArrayLength(Fields) <> 3) and (GetArrayLength(Fields) <> 5) and
         (GetArrayLength(Fields) <> 6) then RaiseException(CustomMessage('InvalidDlcCatalog'));
      Name := Fields[0];
      if (Length(Name) < 6) or (Length(Name) > 44) or (Name[1] = '-') or
         (Copy(Name, Length(Name) - 4, 5) <> '.json') or
         not SafeField(Copy(Name, 1, Length(Name) - 5), DlcAlphabet) or
         (Length(Fields[1]) <> 64) or not SafeField(Fields[1], '0123456789abcdef') or
         not StrToVersion(Fields[2] + '.0', Entry.Minimum) then
        RaiseException(CustomMessage('InvalidDlcCatalog'));
      Entry.FileName := Name;
      Entry.Digest := Fields[1];
      Entry.Title := Copy(Name, 1, Length(Name) - 5);
      Entry.Endpoint := '';
      if GetArrayLength(Fields) >= 5 then begin
        Title := Fields[4];
        if ActiveLanguage = 'ru' then Title := Fields[3];
        if (Title = '') or (Length(Title) > 72) then
          RaiseException(CustomMessage('InvalidDlcCatalog'));
        Entry.Title := Title;
      end;
      if GetArrayLength(Fields) = 6 then begin
        if not DownloadURL(Fields[5]) then RaiseException(CustomMessage('InvalidDlcCatalog'));
        Entry.Endpoint := Fields[5];
      end;
      N := GetArrayLength(DlcEntries);
      if N >= 16 then RaiseException(CustomMessage('InvalidDlcCatalog'));
      for J := 0 to N - 1 do
        if DlcEntries[J].FileName = Name then RaiseException(CustomMessage('InvalidDlcCatalog'));
      SetArrayLength(DlcEntries, N + 1);
      DlcEntries[N] := Entry;
    end;
    if GetArrayLength(DlcEntries) = 0 then begin
      DlcLabel.Caption := CustomMessage('NoDlc');
      Exit;
    end;
    DlcLabel.Caption := CustomMessage('DlcChoices');
    SetArrayLength(DlcKeyPages, GetArrayLength(DlcEntries));
    AfterPage := wpSelectComponents;
    for I := 0 to GetArrayLength(DlcEntries) - 1 do begin
      Title := DlcEntries[I].Title;
      if DlcEntries[I].Endpoint <> '' then begin
        DlcKeyPages[I] := CreateInputQueryPage(AfterPage, CustomMessage('DlcKeysTitle'),
          Title, CustomMessage('DlcKeysHelp') + #13#10 + DlcEntries[I].Endpoint);
        DlcKeyPages[I].Add(Title, True);
        AfterPage := DlcKeyPages[I].ID;
        Title := Title + ' · ' + CustomMessage('DlcPaid');
      end;
      DlcList.AddCheckBox(Title, '', 0, False, True, False, True, nil);
    end;
    DlcList.Visible := True;
  except
    SetArrayLength(DlcEntries, 0);
    DlcLabel.Caption := CustomMessage('InvalidDlcCatalog');
  end;
end;

function SelectedDlc: Boolean;
var
  I: Integer;
begin
  Result := True;
  for I := 0 to GetArrayLength(DlcEntries) - 1 do
    if DlcList.Checked[I] then Exit;
  Result := False;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 0 to GetArrayLength(DlcKeyPages) - 1 do
    if (DlcKeyPages[I] <> nil) and (DlcKeyPages[I].ID = PageID) then begin
      Result := not DlcList.Checked[I];
      Exit;
    end;
end;

function PaidDlcURL(const Entry: TDlcEntry; const Key: String): String;
var
  Request: Variant;
begin
  if (Length(Key) > 128) or not SafeField(Key, 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_')
    then RaiseException(CustomMessage('InvalidDlcKey'));
  Request := CreateOleObject('WinHttp.WinHttpRequest.5.1');
  Request.SetTimeouts(5000, 5000, 10000, 10000);
  Request.Option[6] := False;
  Request.Open('POST', Entry.Endpoint, False);
  Request.SetRequestHeader('Content-Type', 'text/plain; charset=utf-8');
  Request.Send(Key);
  if Request.Status <> 200 then RaiseException(CustomMessage('InvalidDlcKey'));
  Result := Request.ResponseText;
  Result := Trim(Result);
  if not DownloadURL(Result) then RaiseException(CustomMessage('InvalidDlcKey'));
end;

procedure FetchOfficialDLC(const GameVersion: String);
var
  I: Integer;
  Current: Int64;
  Name, URL, Staging: String;
begin
  if not SelectedDlc then Exit;
  Staging := ExpandConstant('{tmp}\kitty-dlc-staging');
  if not ForceDirectories(Staging) or not StrToVersion(GameVersion + '.0', Current) then
    RaiseException(CustomMessage('InvalidDlcCatalog'));
  for I := 0 to GetArrayLength(DlcEntries) - 1 do begin
    Name := DlcEntries[I].FileName;
    DeleteFile(Staging + '\' + Name);
    if not DlcList.Checked[I] then Continue;
    if ComparePackedVersion(Current, DlcEntries[I].Minimum) < 0 then
      RaiseException(CustomMessage('NewerDlcGame') + ' ' + DlcEntries[I].Title);
    URL := DlcBase + 'packages/' + Name;
    if DlcEntries[I].Endpoint <> '' then begin
      if DlcKeyPages[I] = nil then
        RaiseException(CustomMessage('InvalidDlcKey'));
      URL := PaidDlcURL(DlcEntries[I], Trim(DlcKeyPages[I].Values[0]));
    end;
    DownloadTemporaryFile(URL, 'dlcpkg-' + Name, DlcEntries[I].Digest, nil);
    if not FileCopy(ExpandConstant('{tmp}\dlcpkg-') + Name, Staging + '\' + Name, False) then
      RaiseException(CustomMessage('InvalidDlcCatalog'));
  end;
end;


