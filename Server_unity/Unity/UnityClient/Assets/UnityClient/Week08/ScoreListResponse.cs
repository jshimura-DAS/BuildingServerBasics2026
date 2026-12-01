// ScoreListResponse.cs
// /api/ranking のJSONに対応するクラス
using System.Collections.Generic;

[System.Serializable]
public class ScoreItem
{
    public int rank;			 // 追加（第09週）：順位
    public int id;
    public string name;
    public int score;
}

[System.Serializable]
public class ScoreListResponse
{
    public string result;
    public int total;              // 追加（第09週）：登録件数。第08週のクライアントは無視する
    public List<ScoreItem> scores;
}