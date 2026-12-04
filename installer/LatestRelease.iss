var
  SelectedVersion: String;

function InstalledReleaseVersion(Param: String): String;
begin
  Result := SelectedVersion;
end;

function QuotedField(const Json, Field: String): String;
var
  P, E: Integer;
begin
  Result := '';
  P := Pos('"' + Field + '"', Json);
  if P = 0 then Exit;
  P := P + Length(Field) + 2;
  while (P <= Length(Json)) and (Json[P] <= ' ') do P := P + 1;
  if (P > Length(Json)) or (Json[P] <> ':') then Exit;
  P := P + 1;
  while (P <= Length(Json)) and (Json[P] <= ' ') do P := P + 1;
  if (P > Length(Json)) or (Json[P] <> '"') then Exit;
  E := P + 1;
  while (E <= Length(Json)) and (Json[E] <> '"') do E := E + 1;
  if E <= Length(Json) then
    Result := Copy(Json, P + 1, E - P - 1);
end;

function FindGameAsset(const Json: String): String;
var
  P, Start, Depth: Integer;
  InString, Escaped: Boolean;
  C: Char;
  Asset: String;
begin
  Result := '';
  P := Pos('"assets"', Json);
  if P = 0 then Exit;
  while (P <= Length(Json)) and (Json[P] <> '[') do P := P + 1;
  Start := 0;
  Depth := 0;
  InString := False;
  Escaped := False;
  for P := P + 1 to Length(Json) do begin
    C := Json[P];
    if InString then begin
      if Escaped then Escaped := False
      else if C = '\' then Escaped := True
      else if C = '"' then InString := False;
    end else if C = '"' then
      InString := True
    else if C = '{' then begin
      if Depth = 0 then Start := P;
      Depth := Depth + 1;
    end else if C = '}' then begin
      Depth := Depth - 1;
      if (Depth = 0) and (Start > 0) then begin
        Asset := Copy(Json, Start, P - Start + 1);
        if QuotedField(Asset, 'name') = '{#DownloadAsset}' then begin
          Result := Asset;
          Exit;
        end;
      end;
    end else if (Depth = 0) and (C = ']') then
      Exit;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Manifest: AnsiString;
  Tag, Asset, Digest, URL: String;
  ReleaseVersion, CurrentVersion: Int64;
#ifndef NetworkArchive
  DownloadedVersion: Int64;
#endif
  DownloadPage: TDownloadWizardPage;
  I: Integer;
begin
  Result := '';
  DownloadPage := CreateDownloadPage(CustomMessage('DownloadTitle'),
                                     CustomMessage('DownloadDescription'), nil);
  DownloadPage.Show;
  try
    try
      DownloadTemporaryFile('https://api.github.com/repos/Kotyarkich/Kitty-Memory-Leap/releases/latest',
                            'kitty-release.json', '', nil);
      if not LoadStringFromFile(ExpandConstant('{tmp}\kitty-release.json'), Manifest) then
        RaiseException(CustomMessage('InvalidRelease'));
      Tag := QuotedField(String(Manifest), 'tag_name');
      if (Length(Tag) < 2) or (Tag[1] <> 'v') then
        RaiseException(CustomMessage('InvalidRelease'));
      SelectedVersion := Copy(Tag, 2, Length(Tag));
      for I := 1 to Length(SelectedVersion) do
        if (SelectedVersion[I] <> '.') and ((SelectedVersion[I] < '0') or (SelectedVersion[I] > '9')) then
          RaiseException(CustomMessage('InvalidRelease'));
      if not StrToVersion(SelectedVersion + '.0', ReleaseVersion) then
        RaiseException(CustomMessage('InvalidRelease'));
      if GetInstalledGameVersion(CurrentVersion) and
         (ComparePackedVersion(CurrentVersion, ReleaseVersion) > 0) then
        RaiseException(CustomMessage('NewerVersion'));
      Asset := FindGameAsset(String(Manifest));
      Digest := QuotedField(Asset, 'digest');
      URL := '{#Repository}/releases/download/' + Tag + '/{#DownloadAsset}';
      if (QuotedField(Asset, 'browser_download_url') <> URL) or
         (Copy(Digest, 1, 7) <> 'sha256:') or (Length(Digest) <> 71) then
        RaiseException(CustomMessage('InvalidRelease'));
      DeleteFile(ExpandConstant('{tmp}\{#DownloadAsset}'));
      DownloadPage.Add(URL, '{#DownloadAsset}', Copy(Digest, 8, 64));
      DownloadPage.Download;
#ifdef NetworkArchive
      FetchOfficialDLC(SelectedVersion);
#else
      if not GetPackedVersion(ExpandConstant('{tmp}\{#DownloadAsset}'), DownloadedVersion) or
         not SamePackedVersion(ReleaseVersion, DownloadedVersion) then
        RaiseException(CustomMessage('InvalidRelease'));
#endif
    except
      Result := GetExceptionMessage;
    end;
  finally
    DownloadPage.Hide;
  end;
end;

